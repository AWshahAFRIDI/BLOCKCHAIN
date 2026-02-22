# wallet.py - The User App (Port 5001)
# FINAL CLEAN VERSION: No ghost transactions needed!

import requests
from flask import Flask, render_template, request, redirect, session, url_for, flash
import uuid
import json
import os
import time

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_session'
NODE_URL = 'http://localhost:5000'
DB_FILE = 'users.json'

# --- GLOBAL COIN DATA ---
COIN_MARKET = [
    {'name': 'Bitcoin', 'symbol': 'BTC', 'price': 87655.15},
    {'name': 'Ethereum', 'symbol': 'ETH', 'price': 2937.05},
    {'name': 'TetherUS', 'symbol': 'USDT', 'price': 1.00},
    {'name': 'Solana', 'symbol': 'SOL', 'price': 123.13},
    {'name': 'BNB', 'symbol': 'BNB', 'price': 841.85},
    {'name': 'XRP', 'symbol': 'XRP', 'price': 1.85},
    {'name': 'USDC', 'symbol': 'USDC', 'price': 1.00},
    {'name': 'Cardano', 'symbol': 'ADA', 'price': 0.35},
    {'name': 'Avalanche', 'symbol': 'AVAX', 'price': 35.41},
    {'name': 'Dogecoin', 'symbol': 'DOGE', 'price': 0.12},
]

def load_users():
    if not os.path.exists(DB_FILE): return {}
    with open(DB_FILE, 'r') as f: return json.load(f)

def save_users(users):
    with open(DB_FILE, 'w') as f: json.dump(users, f, indent=4)

def get_user_full_name(username):
    users = load_users()
    if username in users:
        fname = users[username].get('first_name', username)
        lname = users[username].get('last_name', '')
        return f"{fname} {lname}"
    return username

@app.route('/')
def index():
    if 'username' in session: return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        users = load_users()
        if username in users and users[username]['password'] == password:
            session['username'] = username
            session['address'] = users[username]['address']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid Login", "error")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        users = load_users()
        if username in users:
            flash("User exists", "error")
            return redirect(url_for('register'))
        
        users[username] = {
            'username': username,
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'password': request.form['password'],
            'address': uuid.uuid4().hex,
            'private_key': uuid.uuid4().hex
        }
        save_users(users)
        flash("Created! Login now.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'username' not in session: return redirect(url_for('login'))
    
    address = session['address']
    usdt_balance = 0
    try:
        response = requests.get(f"{NODE_URL}/get_balance/{address}")
        balances = response.json()['balances']
        usdt_balance = balances.get('USD', 0)
    except:
        pass

    full_name = get_user_full_name(session['username'])
    return render_template('dashboard.html', coins=COIN_MARKET, full_name=full_name, usdt_balance=usdt_balance)

@app.route('/buy_coin', methods=['POST'])
def buy_coin():
    if 'username' not in session: return redirect(url_for('login'))
    
    user_address = session['address']
    coin_symbol = request.form['coin_symbol']
    usdt_amount = float(request.form['usdt_amount'])
    
    coin_price = 0
    for c in COIN_MARKET:
        if c['symbol'] == coin_symbol:
            coin_price = c['price']
            break
            
    if coin_price == 0:
        flash("Error: Coin not found.", "error")
        return redirect(url_for('dashboard'))

    try:
        response = requests.get(f"{NODE_URL}/get_balance/{user_address}")
        balances = response.json()['balances']
        current_usdt = balances.get('USD', 0)
        
        if current_usdt < usdt_amount:
            flash("Insufficient USDT Balance!", "error")
            return redirect(url_for('dashboard'))
            
        requests.post(f"{NODE_URL}/new_transaction", json={
            'sender': user_address, 'recipient': "SYSTEM_EXCHANGE", 'amount': usdt_amount, 'currency': "USD"
        })
        
        coin_quantity = usdt_amount / coin_price
        requests.post(f"{NODE_URL}/new_transaction", json={
            'sender': "SYSTEM_EXCHANGE", 'recipient': user_address, 'amount': coin_quantity, 'currency': coin_symbol
        })
        
        flash(f"Successfully bought {coin_quantity:.4f} {coin_symbol}!", "success")
        
        # Kept the small pause just to be safe with network speed
        time.sleep(1.5)
        
    except Exception as e:
        flash(f"Transaction Failed: {e}", "error")

    return redirect(url_for('dashboard'))

@app.route('/my_wallet')
def my_wallet():
    if 'username' not in session: return redirect(url_for('login'))
    
    address = session['address']
    full_name = get_user_full_name(session['username'])

    try:
        response = requests.get(f"{NODE_URL}/get_balance/{address}")
        balances = response.json()['balances']
        est_value = 0
        for coin in COIN_MARKET:
            sym = coin['symbol']
            price = coin['price']
            if sym == "USDT": sym = "USD"
            qty = balances.get(sym, 0)
            est_value += qty * price
    except:
        balances = {'USD': 0}
        est_value = 0

    return render_template('my_wallet.html', balances=balances, est_value=round(est_value, 2), full_name=full_name)

@app.route('/start_mining', methods=['POST'])
def start_mining():
    if 'username' not in session: return redirect(url_for('login'))
    
    address = session['address']
    try:
        requests.post(f"{NODE_URL}/mine_on_demand", json={'miner_address': address})
        flash("Mining Successful! You earned $50 USD.", "success")
        time.sleep(1.5)
    except:
        flash("Mining Failed. Node offline?", "error")
        
    return redirect(url_for('my_wallet'))

@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    if 'username' not in session: return redirect(url_for('login'))
    
    address = session['address']
    full_name = get_user_full_name(session['username'])

    if request.method == 'POST':
        recipient = request.form['recipient']
        amount = float(request.form['amount'])
        currency = request.form['currency'] 
        
        try:
            response = requests.get(f"{NODE_URL}/get_balance/{address}")
            balances = response.json()['balances']
            check_currency = currency
            if currency == "USDT": check_currency = "USD"

            current_balance = balances.get(check_currency, 0)

            if current_balance < amount:
                flash(f"Insufficient Funds! You only have {current_balance} {currency}", "error")
            else:
                resp = requests.post(f"{NODE_URL}/new_transaction", json={
                    'sender': address, 'recipient': recipient, 'amount': amount, 'currency': check_currency
                })
                
                # --- FIXED: REMOVED GHOST TRANSACTION ---
                # Now that node.py mines after 1 transaction, we don't need the trick anymore.
                
                if resp.status_code == 201: 
                    flash("Success! Coins Sent.", "success")
                    time.sleep(1.5) 

        except Exception as e:
            flash(f"Error Sending: {e}", "error")

    return render_template('transfer.html', user=session['username'], address=address, full_name=full_name, coins=COIN_MARKET)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)