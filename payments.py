from yookassa import Configuration, Payment
import config
import uuid

Configuration.account_id = config.SHOP_ID
Configuration.secret_key = config.SECRET_KEY

def create_payment(user_id, tariff_key):
    tariff = config.TARIFFS[tariff_key]
    payment_id = str(uuid.uuid4())
    
    payment_data = {
        "amount": {"value": str(tariff['price']), "currency": "RUB"},
        "confirmation": {
            "type": "redirect",
            "return_url": f"{config.WEBHOOK_URL}/success"
        },
        "capture": True,
        "description": f"VPN {tariff['name']}",
        "metadata": {
            "user_id": str(user_id),
            "tariff_key": tariff_key
        }
    }
    
    try:
        payment = Payment.create(payment_data)
        return payment.confirmation.confirmation_url
    except Exception as e:
        print(e)
        return None