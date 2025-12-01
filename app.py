import os
from flask import Flask, render_template
from config import Config
from app_extensions import db, login_manager, mail


def create_app():
    """Initialize and configure the AgriConnect Flask app."""
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    # -------------------- Initialize Extensions -------------------- 
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    # Flask-Login configuration
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    # Ensure upload folder exists
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'static/uploads'), exist_ok=True)

    # -------------------- Import Models --------------------
    from models.user import User
    from models.product import Product, BuyingRequest
    from models.wallet import Wallet
    from models.transaction import Transaction

    # -------------------- Flask-Login user loader --------------------
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # -------------------- Register Blueprints --------------------
    from routes.auth import auth_bp
    from routes.farmer import farmer_bp
    from routes.buyer import buyer_bp
    from routes.admin import admin_bp
    from routes.wallet import wallet_bp
    from routes.mpesa import mpesa_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(farmer_bp, url_prefix="/farmer")
    app.register_blueprint(buyer_bp, url_prefix="/buyer")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(wallet_bp, url_prefix="/wallet")
    app.register_blueprint(mpesa_bp, url_prefix="/mpesa")

    # -------------------- Database Setup --------------------
    with app.app_context():
        db.create_all()

        # Create default admin if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@agriconnect.com',
                phone='254700000000',
                role='admin',
                full_name='System Administrator',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.flush()

            # Create admin wallet
            admin_wallet = Wallet(user_id=admin.id, balance=0.0)
            db.session.add(admin_wallet)
            db.session.commit()

            print("✅ Default admin created: username='admin', password='admin123'")

    # -------------------- Public Routes --------------------
    @app.route('/')
    def home():
        """Render the main landing page."""
        # Get recent products
        featured_products = Product.query.filter_by(
            status='approved'
        ).order_by(Product.created_at.desc()).limit(4).all()
        
        # Get active farmers
        featured_farmers = User.query.filter_by(
            role='farmer',
            is_active=True
        ).order_by(User.created_at.desc()).limit(3).all()
        
        return render_template('index.html',
                             featured_products=featured_products,
                             featured_farmers=featured_farmers)

    @app.route('/about')
    def about():
        """About page."""
        return render_template('about.html')

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
