import os
import sys
from app import create_app
from app_extensions import db
from models.user import User
from models.wallet import Wallet

DB_FILE = "database.db"

def reset_database():
    """Delete old DB and create fresh tables."""
    if os.path.exists(DB_FILE):
        print(f"⚠️  Deleting old database '{DB_FILE}'...")
        os.remove(DB_FILE)
    else:
        print("✅ No old database found. Creating new one...")

    app = create_app()
    with app.app_context():
        db.create_all()
        print("✅ Database tables created.")

        # Create default admin if not exists
        admin = User.query.filter_by(username="admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@agriconnect.com",
                phone="254700000000",
                role="admin",
                full_name="System Administrator",
                is_active=True
            )
            admin.set_password("admin123")
            db.session.add(admin)
            db.session.commit()
            print("✅ Default admin created: username='admin', password='admin123'")

            # Create wallet for admin
            admin_wallet = Wallet(user_id=admin.id, balance=0.0)
            db.session.add(admin_wallet)
            db.session.commit()
            print("✅ Wallet created for admin.")

    return app

if __name__ == "__main__":
    app = reset_database()
    print("🚀 Launching Flask app...")
    app.run(debug=True, host="0.0.0.0", port=5000)
