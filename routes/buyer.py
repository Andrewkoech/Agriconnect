from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app_extensions import db
from models.product import Product, BuyingRequest
from models.transaction import Transaction
from models.wallet import Wallet
from utils.decorators import role_required

# Define blueprint with URL prefix (no need to define template folder here)
buyer_bp = Blueprint('buyer', __name__, url_prefix='/buyer')

# ------------------------- BUYER DASHBOARD -------------------------
@buyer_bp.route('/')
@login_required
@role_required('buyer')
def dashboard():
    """Buyer dashboard overview."""
    wallet = Wallet.query.filter_by(user_id=current_user.id).first()
    transactions = Transaction.query.filter_by(buyer_id=current_user.id)\
        .order_by(Transaction.created_at.desc()).limit(5).all()
    total_requests = BuyingRequest.query.filter_by(buyer_id=current_user.id).count()

    return render_template('buyer/dashboard.html',
                           user=current_user,
                           wallet=wallet,
                           transactions=transactions,
                           total_requests=total_requests)


# ------------------------- BROWSE PRODUCTS -------------------------
@buyer_bp.route('/products')
@login_required
@role_required('buyer')
def browse_products():
    """Display available and approved products."""
    products = Product.query.filter_by(status='approved').all()
    return render_template('buyer/products.html', products=products)


# ------------------------- ADD BUYING REQUEST -------------------------
@buyer_bp.route('/requests/add', methods=['GET', 'POST'])
@login_required
@role_required('buyer')
def add_request():
    """Buyer can submit a buying request."""
    if request.method == 'POST':
        crop_name = request.form.get('crop_name')
        quantity_needed = float(request.form.get('quantity_needed'))
        budget_per_unit = float(request.form.get('budget_per_unit'))
        location = request.form.get('location')
        description = request.form.get('description', '')

        buying_request = BuyingRequest(
            buyer_id=current_user.id,
            crop_name=crop_name,
            quantity_needed=quantity_needed,
            budget_per_unit=budget_per_unit,
            location=location,
            description=description,
            status='open'
        )
        db.session.add(buying_request)
        db.session.commit()
        flash('Buying request submitted successfully!', 'success')
        return redirect(url_for('buyer.my_requests'))

    return render_template('buyer/add_request.html')


# ------------------------- MY BUYING REQUESTS -------------------------
@buyer_bp.route('/requests')
@login_required
@role_required('buyer')
def my_requests():
    """List of buying requests made by the buyer."""
    requests = BuyingRequest.query.filter_by(buyer_id=current_user.id).all()
    return render_template('buyer/my_requests.html', requests=requests)


# ------------------------- MY TRANSACTIONS -------------------------
@buyer_bp.route('/transactions')
@login_required
@role_required('buyer')
def transactions():
    """Show all transactions made by the buyer."""
    transactions = Transaction.query.filter_by(buyer_id=current_user.id)\
        .order_by(Transaction.created_at.desc()).all()
    return render_template('buyer/transactions.html', transactions=transactions)


# ------------------------- REQUEST PRODUCT -------------------------
@buyer_bp.route('/product/<int:product_id>/request', methods=['POST'])
@login_required
@role_required('buyer')
def request_product(product_id):
    """Handle product request."""
    product = Product.query.get_or_404(product_id)
    
    # Create a buying request for this product
    buying_request = BuyingRequest(
        buyer_id=current_user.id,
        crop_name=product.crop_name,
        quantity_needed=1,  # Default quantity
        budget_per_unit=product.price_per_unit,
        location=current_user.location,
        description=f"Interested in purchasing {product.crop_name}",
        status='open'
    )
    db.session.add(buying_request)
    db.session.commit()
    
    flash('Request sent to farmer successfully!', 'success')
    return redirect(url_for('buyer.browse_products'))

# ------------------------- BUY PRODUCT -------------------------
@buyer_bp.route('/product/<int:product_id>/buy', methods=['POST'])
@login_required
@role_required('buyer')
def buy_product(product_id):
    """Handle product purchase."""
    product = Product.query.get_or_404(product_id)
    wallet = Wallet.query.filter_by(user_id=current_user.id).first()

    quantity = float(request.form.get('quantity', 1))
    total_amount = product.price_per_unit * quantity

    if wallet.balance < total_amount:
        flash('Insufficient wallet balance. Please top up.', 'danger')
        return redirect(url_for('buyer.browse_products'))

    # Deduct from buyer's wallet
    wallet.balance -= total_amount

    # Record transaction
    transaction = Transaction(
        buyer_id=current_user.id,
        seller_id=product.farmer_id,
        product_id=product.id,
        amount=total_amount,
        transaction_type='purchase',
        status='completed',
        description=f'Purchase of {quantity} {product.unit} {product.crop_name}'
    )

    db.session.add(transaction)
    db.session.commit()

    flash(f'You bought {quantity} {product.unit} of {product.crop_name}', 'success')
    return redirect(url_for('buyer.transactions'))
