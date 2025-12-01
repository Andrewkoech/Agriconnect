from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from app_extensions import db

from models.transaction import Transaction
from models.wallet import Wallet
import uuid

wallet_bp = Blueprint('wallet', __name__, template_folder='../templates/wallet')


# -------------------------
# Utility: Get or create wallet
# -------------------------
def get_or_create_wallet(user_id):
    wallet = Wallet.query.filter_by(user_id=user_id).first()
    if not wallet:
        wallet = Wallet(user_id=user_id, balance=0.0)
        db.session.add(wallet)
        db.session.commit()
    return wallet


# -------------------------
# Wallet Dashboard
# -------------------------
@wallet_bp.route('/')
@login_required
def index():
    wallet = get_or_create_wallet(current_user.id)
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
        .order_by(Transaction.created_at.desc()).all()
    return render_template('wallet/wallet.html', wallet=wallet, transactions=transactions)


# -------------------------
# Wallet Top-up
# -------------------------
@wallet_bp.route('/topup', methods=['GET', 'POST'])
@login_required
def topup():
    wallet = get_or_create_wallet(current_user.id)

    if request.method == 'POST':
        try:
            amount = float(request.form.get('amount', 0))
        except ValueError:
            flash('Enter a valid amount', 'warning')
            return redirect(url_for('wallet.topup'))

        if amount <= 0:
            flash('Enter a valid amount', 'warning')
            return redirect(url_for('wallet.topup'))

        wallet.balance += amount

        transaction = Transaction(
            user_id=current_user.id,
            transaction_type='topup',
            amount=amount,
            description='Wallet top-up',
            reference=f'TOP-{uuid.uuid4().hex[:8].upper()}',
            status='completed'
        )
        db.session.add(transaction)
        db.session.commit()

        flash(f'Wallet topped up successfully with KSh {amount:,.2f}', 'success')
        return redirect(url_for('wallet.index'))

    return render_template('wallet/wallet_topup.html', wallet=wallet)


# -------------------------
# Wallet Withdrawal
# -------------------------
@wallet_bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    wallet = get_or_create_wallet(current_user.id)

    if request.method == 'POST':
        try:
            amount = float(request.form.get('amount', 0))
        except ValueError:
            flash('Invalid amount', 'danger')
            return redirect(url_for('wallet.withdraw'))

        phone = request.form.get('phone')
        if not phone:
            flash('Phone number is required', 'warning')
            return redirect(url_for('wallet.withdraw'))

        if amount > wallet.balance:
            flash('Insufficient balance', 'danger')
            return redirect(url_for('wallet.withdraw'))

        if amount < 10:
            flash('Minimum withdrawal amount is KSh 10', 'warning')
            return redirect(url_for('wallet.withdraw'))

        # Deduct from wallet
        wallet.balance -= amount

        transaction = Transaction(
            user_id=current_user.id,
            transaction_type='withdrawal',
            amount=-amount,
            description=f'Withdrawal to {phone}',
            reference=f'WDR-{uuid.uuid4().hex[:8].upper()}',
            status='completed'
        )
        db.session.add(transaction)
        db.session.commit()

        flash(f'Withdrawal of KSh {amount:,.2f} initiated to {phone}', 'success')
        return redirect(url_for('wallet.index'))

    return render_template('wallet/wallet_withdraw.html', wallet=wallet)


# -------------------------
# View All Transactions
# -------------------------
@wallet_bp.route('/transactions')
@login_required
def transactions():
    wallet = get_or_create_wallet(current_user.id)
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
        .order_by(Transaction.created_at.desc()).all()
    return render_template('wallet/transactions.html', wallet=wallet, transactions=transactions)
