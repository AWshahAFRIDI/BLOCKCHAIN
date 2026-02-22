import hashlib
import json
import time
import pickle
import os
from transaction import Transaction

class Block:
    def __init__(self, index, transactions, previous_hash, nonce=0):
        self.index = index
        self.timestamp = time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.compute_hash()

    def compute_hash(self):
        tx_data = [tx.to_dict() for tx in self.transactions]
        block_data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": tx_data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }
        block_string = json.dumps(block_data, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

class Blockchain:
    def __init__(self):
        self.chain = []
        self.current_transactions = []
        self.difficulty = 3
        self.filename = 'blockchain_data.pkl'

        if os.path.exists(self.filename):
            self.load_chain()
        else:
            self.create_genesis_block()

    def create_genesis_block(self):
        genesis_tx = Transaction.coinbase_tx("Genesis_Wallet")
        genesis_block = Block(0, [genesis_tx], "0")
        self.mine_block(genesis_block)
        self.chain.append(genesis_block)
        self.save_chain()

    def get_last_block(self):
        return self.chain[-1]

    # UPDATED: Now accepts 'timestamp'
    def add_transaction(self, sender, recipient, amount, signature, timestamp):
        # Pass the timestamp to the Transaction so the ID matches!
        new_tx = Transaction(sender, recipient, amount, timestamp)
        new_tx.signature = signature

        if new_tx.verify_transaction(sender):
            self.current_transactions.append(new_tx)
            self.save_chain()
            return self.get_last_block().index + 1
        else:
            print("❌ Error: Invalid Transaction Signature!")
            return False

    def add_block(self):
        last_block = self.get_last_block()
        reward_tx = Transaction.coinbase_tx("Miner_Wallet", value=50)
        block_transactions = [reward_tx] + self.current_transactions

        new_block = Block(
            index=last_block.index + 1,
            transactions=block_transactions,
            previous_hash=last_block.hash 
        )
        
        print(f"Mining block {new_block.index}...")
        new_block = self.mine_block(new_block)
        
        self.chain.append(new_block)
        self.current_transactions = []
        self.save_chain()
        return new_block

    def mine_block(self, block):
        target = "0" * self.difficulty
        while block.hash[:self.difficulty] != target:
            block.nonce += 1
            block.hash = block.compute_hash()
        return block

    def save_chain(self):
        with open(self.filename, 'wb') as f:
            pickle.dump((self.chain, self.current_transactions), f)

    def load_chain(self):
        with open(self.filename, 'rb') as f:
            self.chain, self.current_transactions = pickle.load(f)