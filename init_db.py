from app import create_app, db
from models.user import User
from models.wallet import Wallet
from models.product import Product
from models.transaction import Transaction
from werkzeug.security import generate_password_hash
import random

def init_db():
    app = create_app()
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create admin if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            # Create admin user
            admin = User(
                username='admin',
                email='admin@agriconnect.com',
                full_name='System Administrator',
                phone='0700000000',
                role='admin',
                location='Nairobi',
                is_active=True
            )
            admin.set_password('admin123')  # Set a secure password in production
            db.session.add(admin)
            db.session.flush()  # Get the ID without committing transaction
            
            # Create admin wallet
            admin_wallet = Wallet(
                user_id=admin.id,
                balance=0.0
            )
            db.session.add(admin_wallet)
            
        # Create sample farmers if none exist
        if not User.query.filter_by(role='farmer').first():
            farmers = [
                {
                    'username': 'john_kamau',
                    'email': 'john@farmer.com',
                    'full_name': 'John Kamau',
                    'location': 'Kiambu',
                    'phone': '0712345678'
                },
                {
                    'username': 'mary_wanjiku',
                    'email': 'mary@farmer.com',
                    'full_name': 'Mary Wanjiku',
                    'location': 'Nakuru',
                    'phone': '0723456789'
                },
                {
                    'username': 'peter_ochieng',
                    'email': 'peter@farmer.com',
                    'full_name': 'Peter Ochieng',
                    'location': 'Kisumu',
                    'phone': '0734567890'
                }
            ]
            
            for farmer_data in farmers:
                farmer = User(
                    username=farmer_data['username'],
                    email=farmer_data['email'],
                    full_name=farmer_data['full_name'],
                    phone=farmer_data['phone'],
                    location=farmer_data['location'],
                    role='farmer',
                    is_active=True
                )
                farmer.set_password('farmer123')
                db.session.add(farmer)
                db.session.flush()  # Get the ID without committing transaction
                
                # Create farmer wallet
                farmer_wallet = Wallet(
                    user_id=farmer.id,
                    balance=0.0
                )
                db.session.add(farmer_wallet)
            
        db.session.commit()
        
        # Add sample products if none exist
        if not Product.query.first():
            products = [
                {
                    'crop_name': 'Fresh Tomatoes',
                    'description': 'Farm fresh tomatoes, perfect for salads and cooking',
                    'price_per_unit': 120.00,
                    'quantity': 100,
                    'unit': 'kg',
                    'location': 'Kiambu',
                    'image_url': 'https://images.unsplash.com/photo-1546378197-8d5271f4c48f?w=800&auto=format&fit=crop'
                },
                {
                    'crop_name': 'Green Maize',
                    'description': 'Sweet and fresh green maize',
                    'price_per_unit': 50.00,
                    'quantity': 200,
                    'unit': 'pieces',
                    'location': 'Nakuru',
                    'image_url': 'https://images.unsplash.com/photo-1551754655-cd27e38d2076?w=800&auto=format&fit=crop'
                },
                {
                    'crop_name': 'Red Onions',
                    'description': 'Large red onions, perfect for cooking',
                    'price_per_unit': 80.00,
                    'quantity': 150,
                    'unit': 'kg',
                    'location': 'Kisumu',
                    'image_url': 'https://images.unsplash.com/photo-1580201092675-a0a6a6cafbb1?w=800&auto=format&fit=crop'
                },
                {
                    'crop_name': 'Fresh Milk',
                    'description': 'Fresh cow milk from our farm',
                    'price_per_unit': 60.00,
                    'quantity': 100,
                    'unit': 'litre',
                    'location': 'Kiambu',
                    'image_url': 'https://images.unsplash.com/photo-1550583724-b2692b85b150?w=800&auto=format&fit=crop'
                }
            ]
            
            farmers = User.query.filter_by(role='farmer').all()
            
            for product_data in products:
                product = Product(
                    crop_name=product_data['crop_name'],
                    description=product_data['description'],
                    price_per_unit=product_data['price_per_unit'],
                    quantity=product_data['quantity'],
                    unit=product_data['unit'],
                    location=product_data['location'],
                    image_url=product_data['image_url'],
                    farmer_id=random.choice(farmers).id,
                    status='approved',
                    is_available=True
                )
                db.session.add(product)
            
        db.session.commit()
        print("✅ Database initialized successfully!")

if __name__ == '__main__':
    init_db()