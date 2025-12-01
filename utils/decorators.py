from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user
from typing import Callable

def role_required(*roles: str) -> Callable:
    """
    Decorator to restrict access to users with specific roles.

    Usage:
        @role_required('admin')
        @role_required('farmer', 'buyer')
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))

            if current_user.role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('auth.index'))  # redirect to homepage/dashboard

            return f(*args, **kwargs)
        return decorated_function
    return decorator
