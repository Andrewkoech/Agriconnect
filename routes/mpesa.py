from flask import Blueprint, request, jsonify, current_app
from flask_login import current_user, login_required
import requests
import base64
from datetime import datetime
import uuid
from app_extensions import db

from models.transaction import Transaction
from models.wallet import Wallet

mpesa_bp = Blueprint('mpesa', __name__)

# -------------------------
# HELPER: GET MPESA ACCESS TOKEN
# -------------------------
def get_mpesa_access_token():
    """Get M-Pesa API access token"""
    consumer_key = current_app.config['MPESA_CONSUMER_KEY']
    consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']
    
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    
    try:
        response = requests.get(api_url, auth=(consumer_key, consumer_secret))
        response.raise_for_status()
        return response.json().get('access_token')
    except Exception as e:
        print(f"Error getting access token: {e}")
        return None


# -------------------------
# STK PUSH: Wallet Top-up
# -------------------------
@mpesa_bp.route('/stk-push', methods=['POST'])
@login_required
def stk_push():
    """Initiate STK Push for wallet top-up"""
    data = request.get_json()
    amount = int(data.get('amount', 0))
    phone = data.get('phone', '').replace('+', '')
    
    if amount < 10:
        return jsonify({'success': False, 'message': 'Minimum amount is KSh 10'}), 400
    
    access_token = get_mpesa_access_token()
    if not access_token:
        return jsonify({'success': False, 'message': 'Failed to connect to M-Pesa'}), 500
    
    # M-Pesa STK Push API endpoint
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    shortcode = current_app.config['MPESA_SHORTCODE']
    passkey = current_app.config['MPESA_PASSKEY']
    password = base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode('utf-8')
    
    transaction_reference = f"TOPUP-{uuid.uuid4().hex[:8].upper()}"
    
    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone,
        "PartyB": shortcode,
        "PhoneNumber": phone,
        "CallBackURL": current_app.config['MPESA_CALLBACK_URL'],
        "AccountReference": transaction_reference,
        "TransactionDesc": "AgriConnect Wallet Top-up"
    }
    
    # Create pending transaction
    transaction = Transaction(
        user_id=current_user.id,
        transaction_type='topup',
        amount=amount,
        description=f'M-Pesa top-up from {phone}',
        reference=transaction_reference,
        status='pending'
    )
    db.session.add(transaction)
    db.session.commit()
    
    try:
        response = requests.post(api_url, json=payload, headers=headers)
        response_data = response.json()
        
        if response_data.get('ResponseCode') == '0':
            return jsonify({
                'success': True,
                'message': 'Please check your phone to complete payment',
                'CheckoutRequestID': response_data.get('CheckoutRequestID')
            })
        else:
            transaction.status = 'failed'
            db.session.commit()
            return jsonify({
                'success': False,
                'message': response_data.get('ResponseDescription', 'Transaction failed')
            }), 400
    
    except Exception as e:
        transaction.status = 'failed'
        db.session.commit()
        return jsonify({'success': False, 'message': str(e)}), 500


# -------------------------
# MPESA CALLBACK
# -------------------------
@mpesa_bp.route('/callback', methods=['POST'])
def callback():
    """Handle M-Pesa STK Push callback"""
    data = request.get_json()
    
    stk_callback = data.get('Body', {}).get('stkCallback', {})
    result_code = stk_callback.get('ResultCode')
    
    if result_code == 0:
        # Payment successful
        callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
        metadata = {item.get('Name'): item.get('Value') for item in callback_metadata}

        transaction_reference = stk_callback.get('CheckoutRequestID')
        transaction = Transaction.query.filter_by(reference=transaction_reference).first()

        if transaction:
            wallet = Wallet.query.filter_by(user_id=transaction.user_id).first()
            if wallet:
                wallet.balance += metadata.get('Amount', 0)
            transaction.status = 'completed'
            transaction.mpesa_receipt = metadata.get('MpesaReceiptNumber')
            db.session.commit()
    
    return jsonify({'ResultCode': 0, 'ResultDesc': 'Success'})


# -------------------------
# B2C PAYMENT (Withdrawal)
# -------------------------
@mpesa_bp.route('/b2c-payment', methods=['POST'])
@login_required
def b2c_payment():
    """Initiate B2C payment for withdrawal"""
    data = request.get_json()
    amount = int(data.get('amount', 0))
    phone = data.get('phone', '').replace('+', '')
    
    access_token = get_mpesa_access_token()
    if not access_token:
        return jsonify({'success': False, 'message': 'Failed to connect to M-Pesa'}), 500
    
    api_url = "https://sandbox.safaricom.co.ke/mpesa/b2c/v1/paymentrequest"
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "InitiatorName": current_app.config['MPESA_INITIATOR_NAME'],
        "SecurityCredential": current_app.config['MPESA_SECURITY_CREDENTIAL'],
        "CommandID": "BusinessPayment",
        "Amount": amount,
        "PartyA": current_app.config['MPESA_B2C_SHORTCODE'],
        "PartyB": phone,
        "Remarks": "AgriConnect Withdrawal",
        "QueueTimeOutURL": current_app.config['MPESA_CALLBACK_URL'],
        "ResultURL": current_app.config['MPESA_CALLBACK_URL'],
        "Occasion": "Withdrawal"
    }
    
    try:
        response = requests.post(api_url, json=payload, headers=headers)
        return jsonify(response.json())
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
