import hashlib
import json
import time
import binascii
import ecdsa

class Transaction:
    # UPDATED: Now accepts an optional 'timestamp'
    def __init__(self, sender_address, recipient_address, value, timestamp=None):
        self.sender_address = sender_address
        self.recipient_address = recipient_address
        self.value = value
        
        # If a timestamp is provided, use it. Otherwise, use current time.
        if timestamp:
            self.timestamp = timestamp
        else:
            self.timestamp = time.time()
            
        self.signature = None 
        self.tx_id = self.calculate_tx_id()

    def calculate_tx_id(self):
        tx_dict = {
            "sender_address": self.sender_address,
            "recipient_address": self.recipient_address,
            "value": self.value,
            "timestamp": self.timestamp
        }
        tx_string = json.dumps(tx_dict, sort_keys=True)
        return hashlib.sha256(tx_string.encode()).hexdigest()

    def to_dict(self):
        return {
            "sender_address": self.sender_address,
            "recipient_address": self.recipient_address,
            "value": self.value,
            "timestamp": self.timestamp,
            "tx_id": self.tx_id,
            "signature": self.signature
        }

    def sign_transaction(self, private_key_hex):
        private_key_object = ecdsa.SigningKey.from_string(
            binascii.unhexlify(private_key_hex), 
            curve=ecdsa.SECP256k1
        )
        signature = private_key_object.sign(self.tx_id.encode())
        self.signature = binascii.hexlify(signature).decode()

    def verify_transaction(self, public_key_hex):
        try:
            public_key_object = ecdsa.VerifyingKey.from_string(
                binascii.unhexlify(public_key_hex), 
                curve=ecdsa.SECP256k1
            )
            current_tx_id = self.calculate_tx_id()
            return public_key_object.verify(
                binascii.unhexlify(self.signature),
                current_tx_id.encode()
            )
        except:
            return False

    @staticmethod
    def coinbase_tx(recipient_address, value=50):
        tx = Transaction("COINBASE", recipient_address, value)
        return tx