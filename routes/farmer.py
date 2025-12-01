from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app_extensions import db
from utils.decorators import role_required
from models.product import Product
from models.transaction import Transaction
from models.wallet import Wallet

# Define Blueprint with proper prefix
farmer_bp = Blueprint('farmer', __name__, url_prefix='/farmer')


# ------------------- FARMER DASHBOARD -------------------
@farmer_bp.route('/')
@login_required
@role_required('farmer')
def dashboard():
    """Farmer dashboard showing own products and sales summary."""
    products = Product.query.filter_by(farmer_id=current_user.id).all()

    total_sales = db.session.query(
        db.func.sum(Transaction.amount)
    ).filter(
        Transaction.seller_id == current_user.id,
        Transaction.status == 'completed',
        Transaction.transaction_type == 'purchase'
    ).scalar() or 0

    return render_template(
        'farmer/farmer_dashboard.html',
        products=products,
        total_sales=total_sales
    )


# ------------------- MY PRODUCTS PAGE -------------------
@farmer_bp.route('/products')
@login_required
@role_required('farmer')
def products():
    """List all products belonging to the logged-in farmer."""
    products = Product.query.filter_by(farmer_id=current_user.id).order_by(Product.created_at.desc()).all()
    return render_template('farmer/farmer_products.html', products=products)


# ------------------- ADD PRODUCT -------------------
@farmer_bp.route('/product/add', methods=['GET', 'POST'])
@login_required
@role_required('farmer')
def add_product():
    if request.method == 'POST':
        crop_name = request.form['crop_name']
        quantity = float(request.form['quantity'])
        unit = request.form.get('unit', 'kg')
        price_per_unit = float(request.form['price_per_unit'])
        location = request.form['location']
        description = request.form.get('description', '')

        product = Product(
            farmer_id=current_user.id,
            crop_name=crop_name,
            quantity=quantity,
            unit=unit,
            price_per_unit=price_per_unit,
            location=location,
            description=description,
            status='pending'  # pending admin approval
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{crop_name}" added successfully and pending approval', 'success')
        return redirect(url_for('farmer.products'))

    return render_template('farmer/farmer_add_product.html')


# ------------------- EDIT PRODUCT -------------------
@farmer_bp.route('/product/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('farmer')
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)

    if product.farmer_id != current_user.id:
        flash('You are not authorized to edit this product', 'danger')
        return redirect(url_for('farmer.products'))

    if request.method == 'POST':
        product.crop_name = request.form['crop_name']
        product.quantity = float(request.form['quantity'])
        product.unit = request.form.get('unit', product.unit)
        product.price_per_unit = float(request.form['price_per_unit'])
        product.location = request.form['location']
        product.description = request.form.get('description', product.description)
        db.session.commit()
        flash(f'Product "{product.crop_name}" updated successfully', 'success')
        return redirect(url_for('farmer.products'))

    return render_template('farmer/farmer_edit_product.html', product=product)


# ------------------- DELETE PRODUCT -------------------
@farmer_bp.route('/product/<int:product_id>/delete')
@login_required
@role_required('farmer')
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)

    if product.farmer_id != current_user.id:
        flash('You are not authorized to delete this product', 'danger')
        return redirect(url_for('farmer.products'))

    db.session.delete(product)
    db.session.commit()
    flash(f'Product "{product.crop_name}" deleted successfully', 'success')
    return redirect(url_for('farmer.products'))


# ------------------- VIEW PRODUCT SALES -------------------
@farmer_bp.route('/product/<int:product_id>/sales')
@login_required
@role_required('farmer')
def product_sales(product_id):
    """View completed transactions for a specific product."""
    product = Product.query.get_or_404(product_id)

    if product.farmer_id != current_user.id:
        flash('You are not authorized to view this product\'s sales', 'danger')
        return redirect(url_for('farmer.products'))

    transactions = Transaction.query.filter_by(
        product_id=product.id,
        seller_id=current_user.id,
        status='completed'
    ).all()

    total_revenue = sum(t.amount for t in transactions)
    return render_template(
        'farmer/farmer_product_sales.html',
        product=product,
        transactions=transactions,
        total_revenue=total_revenue
    )


# ------------------- FARMER TRANSACTIONS (ALL SALES) -------------------
@farmer_bp.route('/transactions')
@login_required
@role_required('farmer')
def transactions():
    """View all transactions related to the current farmer."""
    transactions = Transaction.query.filter_by(seller_id=current_user.id).order_by(Transaction.timestamp.desc()).all()
    return render_template('farmer/transactions.html', transactions=transactions)
