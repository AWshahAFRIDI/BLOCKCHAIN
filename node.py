# node.py - The Blockchain Server (Port 5000)
# FINAL VERSION: Instant Mining + Dedicated Search Page

from flask import Flask, render_template, request, jsonify, redirect, url_for
import hashlib
import json
from datetime import datetime
import pytz

app = Flask(__name__)

def ensure_hash(value):
    if len(value) > 30: return value
    return hashlib.sha256(value.encode()).hexdigest()[:32] + "..."

class Blockchain:
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        self.new_block(previous_hash='1', proof=100)

    def new_block(self, proof, previous_hash=None):
        pk_time = pytz.timezone('Asia/Karachi')
        block = {
            'index': len(self.chain) + 1,
            'timestamp': datetime.now(pk_time).strftime("%Y-%m-%d %H:%M:%S"),
            'transactions': self.pending_transactions,
            'proof': proof,
            'previous_hash': previous_hash or self.hash(self.chain[-1]),
            'hash': None
        }
        block['hash'] = self.hash(block)
        self.pending_transactions = [] 
        self.chain.append(block)
        return block

    @property
    def last_block(self):
        return self.chain[-1]

    @staticmethod
    def hash(block):
        block_copy = block.copy()
        block_copy['hash'] = None
        block_string = json.dumps(block_copy, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def add_transaction(self, sender, recipient, amount, currency="USD", check_mining=True):
        self.pending_transactions.append({
            'sender': ensure_hash(sender),
            'recipient': ensure_hash(recipient),
            'amount': float(amount),
            'currency': currency
        })
        
        # MINE IMMEDIATELY: Mines a block after just 1 transaction
        if check_mining and len(self.pending_transactions) >= 1:
            self.mine_block_logic()
            
        return self.last_block['index'] + 1

    def proof_of_work(self, last_proof):
        proof = 0
        while self.valid_proof(last_proof, proof) is False:
            proof += 1
        return proof

    @staticmethod
    def valid_proof(last_proof, proof):
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:4] == "0000"

    def get_balance(self, address):
        balances = {'USD': 0, 'BTC': 0, 'ETH': 0, 'SOL': 0}
        for block in self.chain:
            for tx in block['transactions']:
                coin = tx.get('currency', 'USD')
                if coin not in balances: balances[coin] = 0
                
                if tx['recipient'] == address:
                    balances[coin] += tx['amount']
                if tx['sender'] == address:
                    balances[coin] -= tx['amount']
        return balances
    
    def find_history(self, address):
        history = []
        tx_count = 0
        
        # Scan the entire blockchain for this address
        for block in self.chain:
            for tx in block['transactions']:
                if tx['sender'] == address or tx['recipient'] == address:
                    tx_record = tx.copy()
                    tx_record['block_index'] = block['index']
                    tx_record['timestamp'] = block['timestamp']
                    history.append(tx_record)
                    tx_count += 1
                    
        return {'history': history, 'count': tx_count, 'balance': self.get_balance(address)}

    def mine_block_logic(self):
        last_block = self.last_block
        last_proof = last_block['proof']
        proof = self.proof_of_work(last_proof)
        
        previous_hash = self.hash(last_block)
        self.new_block(proof, previous_hash)

blockchain = Blockchain()

# --- Routes ---

@app.route('/')
def index():
    # Shows the main dashboard (node_index.html)
    return render_template('node_index.html', blockchain=blockchain)

@app.route('/search')
def search():
    # Get address from URL parameters (e.g., /search?search_address=xyz)
    address = request.args.get('search_address')
    
    if not address:
        return redirect(url_for('index'))
        
    # Perform search logic
    search_result = blockchain.find_history(address.strip())
    
    # Render the separate results page
    return render_template('search_result.html', address=address, search_result=search_result)

@app.route('/new_transaction', methods=['POST'])
def new_transaction():
    values = request.get_json()
    required = ['sender', 'recipient', 'amount']
    if not all(k in values for k in required): return 'Missing values', 400
    
    currency = values.get('currency', 'USD')
    blockchain.add_transaction(values['sender'], values['recipient'], values['amount'], currency, check_mining=True)
    return jsonify({'message': 'Transaction received'}), 201

@app.route('/get_balance/<address>', methods=['GET'])
def get_balance(address):
    balances = blockchain.get_balance(address)
    return jsonify({'balances': balances}), 200

@app.route('/mine_on_demand', methods=['POST'])
def mine_on_demand():
    values = request.get_json()
    miner_address = values.get('miner_address')
    
    last_block = blockchain.last_block
    last_proof = last_block['proof']
    proof = blockchain.proof_of_work(last_proof)

    blockchain.add_transaction(sender="MINING_REWARD", recipient=miner_address, amount=50, currency="USD", check_mining=False)

    previous_hash = blockchain.hash(last_block)
    blockchain.new_block(proof, previous_hash)

    return jsonify({'message': "Block Mined!", 'reward': 50}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)