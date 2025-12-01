from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app_extensions import db
from models.user import User
from models.wallet import Wallet

auth_bp = Blueprint('auth', __name__)

# ------------------- Helper -------------------
def redirect_based_on_role(user):
    if user.role == 'farmer':
        return url_for('farmer.dashboard')
    elif user.role == 'buyer':
        return url_for('buyer.dashboard')
    elif user.role == 'admin':
        return url_for('admin.dashboard')
    return url_for('auth.login')


# ------------------- Index -------------------
@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(redirect_based_on_role(current_user))
    return redirect(url_for('auth.login'))


# ------------------- Login -------------------
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(redirect_based_on_role(current_user))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return redirect(url_for('auth.login'))

            login_user(user)
            next_page = request.args.get('next') or redirect_based_on_role(user)
            flash(f'Welcome back, {user.full_name}!', 'success')
            return redirect(next_page)
        else:
            flash('Invalid username or password', 'danger')

    return render_template('auth/login.html')


# ------------------- Register -------------------
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(redirect_based_on_role(current_user))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        phone = request.form.get('phone')
        full_name = request.form.get('full_name')
        role = request.form.get('role', 'farmer')
        location = request.form.get('location')

        # ------------------- Validation -------------------
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('auth.register'))

        # ------------------- Create User -------------------
        user = User(
            username=username,
            email=email,
            phone=phone,
            full_name=full_name,
            role=role,
            location=location
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        # ------------------- Create Wallet -------------------
        wallet = Wallet(user_id=user.id, balance=0.0)
        db.session.add(wallet)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


# ------------------- Logout -------------------
@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
