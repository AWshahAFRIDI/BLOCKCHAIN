import requests
from wallet import Wallet
from transaction import Transaction

print("Generating Shah's Wallet...")
shah_wallet = Wallet()
shah_public_key = shah_wallet.public_key.to_string().hex()
shah_private_key = shah_wallet.private_key.to_string().hex()

recipient = "Khan_Address"
amount = 50

print("Creating and Signing Transaction...")
tx = Transaction(shah_public_key, recipient, amount)
tx.sign_transaction(shah_private_key)

# UPDATED: We MUST send the timestamp so the server uses the exact same one!
transaction_data = {
    'sender': shah_public_key,
    'recipient': recipient,
    'amount': amount,
    'signature': tx.signature,
    'timestamp': tx.timestamp # <--- This is the key fix
}

url = 'http://127.0.0.1:5000/transactions/new'
print("Sending to Blockchain Server...")

try:
    response = requests.post(url, json=transaction_data)
    print(f"Status Code: {response.status_code}")
    print(f"Server Response: {response.text}")
except:
    print("Error: Is the server running?")