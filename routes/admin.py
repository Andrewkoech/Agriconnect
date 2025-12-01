from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import current_user, login_required
from app_extensions import db
from models.user import User
from models.product import Product
from models.transaction import Transaction
from models.wallet import Wallet
from utils.decorators import role_required
from sqlalchemy import func
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

# ------------------------- UTILS -------------------------
def date_format(column):
    """Ensure date formatting works for both SQLite and PostgreSQL"""
    try:
        # SQLite
        return func.strftime('%Y-%m', column)
    except Exception:
        # PostgreSQL
        return func.to_char(column, 'YYYY-MM')

# ------------------------- ADMIN DASHBOARD -------------------------
@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    total_farmers = User.query.filter_by(role='farmer').count()
    total_buyers = User.query.filter_by(role='buyer').count()
    total_products = Product.query.count()
    pending_products = Product.query.filter_by(status='pending').count()

    total_transactions = Transaction.query.filter_by(status='completed').count()
    total_volume = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.status == 'completed',
        Transaction.transaction_type.in_(['purchase', 'topup'])
    ).scalar() or 0

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_products = Product.query.order_by(Product.created_at.desc()).limit(5).all()
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()

    top_crops = db.session.query(
        Product.crop_name,
        func.count(Transaction.id).label('count')
    ).join(Transaction, Transaction.product_id == Product.id)\
     .group_by(Product.crop_name)\
     .order_by(func.count(Transaction.id).desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                           total_farmers=total_farmers,
                           total_buyers=total_buyers,
                           total_products=total_products,
                           pending_products=pending_products,
                           total_transactions=total_transactions,
                           total_volume=total_volume,
                           recent_users=recent_users,
                           recent_products=recent_products,
                           recent_transactions=recent_transactions,
                           top_crops=top_crops)

# ------------------------- MANAGE USERS -------------------------
@admin_bp.route('/users')
@login_required
@role_required('admin')
def users():
    role_filter = request.args.get('role', '')
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)
    users = query.all()
    return render_template('admin/users.html', users=users)

@admin_bp.route('/user/<int:user_id>/toggle-status')
@login_required
@role_required('admin')
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)

    if user.role == 'admin':
        flash('Cannot deactivate admin accounts', 'danger')
        return redirect(url_for('admin.users'))

    user.is_active = not user.is_active
    db.session.commit()

    status = 'activated' if user.is_active else 'deactivated'
    flash(f'User {user.username} has been {status}', 'success')
    return redirect(url_for('admin.users'))

# ------------------------- PRODUCTS -------------------------
@admin_bp.route('/products')
@login_required
@role_required('admin')
def products():
    status_filter = request.args.get('status', '')
    query = Product.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    products = query.all()
    return render_template('admin/products.html', products=products)

@admin_bp.route('/product/<int:product_id>/approve')
@login_required
@role_required('admin')
def approve_product(product_id):
    product = Product.query.get_or_404(product_id)
    product.status = 'approved'
    db.session.commit()
    flash(f'Product "{product.crop_name}" has been approved', 'success')
    return redirect(url_for('admin.products'))

@admin_bp.route('/product/<int:product_id>/reject')
@login_required
@role_required('admin')
def reject_product(product_id):
    product = Product.query.get_or_404(product_id)
    product.status = 'rejected'
    db.session.commit()
    flash(f'Product "{product.crop_name}" has been rejected', 'warning')
    return redirect(url_for('admin.products'))

# ------------------------- TRANSACTIONS -------------------------
@admin_bp.route('/transactions')
@login_required
@role_required('admin')
def transactions():
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    return render_template('admin/transactions.html', transactions=transactions)

# ------------------------- ANALYTICS -------------------------
@admin_bp.route('/analytics')
@login_required
@role_required('admin')
def analytics():
    monthly_data = db.session.query(
        date_format(Transaction.created_at).label('month'),
        func.count(Transaction.id).label('count'),
        func.sum(Transaction.amount).label('total')
    ).filter(Transaction.status == 'completed')\
     .group_by('month').order_by('month').all()

    crop_data = db.session.query(
        Product.crop_name,
        func.count(Product.id).label('count')
    ).group_by(Product.crop_name).all()

    user_growth = db.session.query(
        date_format(User.created_at).label('month'),
        User.role,
        func.count(User.id).label('count')
    ).group_by('month', User.role).order_by('month').all()

    return render_template('admin/analytics.html',
                           monthly_data=monthly_data,
                           crop_data=crop_data,
                           user_growth=user_growth)

# ------------------------- API -------------------------
@admin_bp.route('/api/analytics-data')
@login_required
@role_required('admin')
def analytics_data():
    monthly_transactions = db.session.query(
        date_format(Transaction.created_at).label('month'),
        func.sum(Transaction.amount).label('total')
    ).filter(
        Transaction.status == 'completed',
        Transaction.transaction_type.in_(['purchase', 'topup'])
    ).group_by('month').order_by('month').limit(12).all()

    months = [m[0] for m in monthly_transactions]
    volumes = [float(m[1]) if m[1] else 0 for m in monthly_transactions]

    top_crops = db.session.query(
        Product.crop_name,
        func.count(Transaction.id).label('count')
    ).join(Transaction, Transaction.product_id == Product.id)\
     .group_by(Product.crop_name)\
     .order_by(func.count(Transaction.id).desc()).limit(10).all()

    crop_names = [c[0] for c in top_crops]
    crop_counts = [c[1] for c in top_crops]

    return jsonify({
        'monthly': {'labels': months, 'data': volumes},
        'crops': {'labels': crop_names, 'data': crop_counts}
    })
