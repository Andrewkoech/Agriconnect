from datetime import datetime
from app_extensions import db

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)

    # General user for transaction
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    transaction_type = db.Column(db.String(20), nullable=False)  # purchase, topup
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))
    reference = db.Column(db.String(100), unique=True, index=True)
    status = db.Column(db.String(20), default='pending')
    mpesa_receipt = db.Column(db.String(100))

    # Buyer, seller, product
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='SET NULL'), index=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships (use back_populates)
    user = db.relationship('User', foreign_keys=[user_id], lazy=True)
    buyer_user = db.relationship('User', foreign_keys=[buyer_id], backref='purchases', lazy=True)
    seller_user = db.relationship('User', foreign_keys=[seller_id], backref='sales', lazy=True)
    product = db.relationship('Product', back_populates='transactions', lazy=True)

    def __repr__(self):
        return f'<Transaction {self.reference}>'
