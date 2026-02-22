from wallet import Wallet
from transaction import Transaction

# 1. Setup Shah's Wallet
print("--- 1. Setting up Shah's Wallet ---")
shah_wallet = Wallet()
shah_private_key = shah_wallet.private_key.to_string().hex()
shah_public_key = shah_wallet.public_key.to_string().hex() # We need this for verification
shah_address = shah_wallet.address
print(f"Shah's Address: {shah_address}")

# 2. Create Transaction
print("\n--- 2. Creating Transaction (Shah pays Khan 50) ---")
tx = Transaction(shah_address, "Khan_Address", 50)
print(f"Tx ID: {tx.tx_id}")

# 3. Sign it
print("\n--- 3. Signing Transaction ---")
tx.sign_transaction(shah_private_key)
print("Signed!")

# 4. Verify it (The Moment of Truth!)
print("\n--- 4. Verifying Transaction ---")
is_valid = tx.verify_transaction(shah_public_key)

if is_valid:
    print("✅ SUCCESS: The signature is VALID! Shah sent this money.")
else:
    print("❌ ERROR: Invalid signature! Someone is cheating.")

# --- 5. HACKER TEST (Optional) ---
print("\n--- 5. Hacker Test (Tampering) ---")
tx.value = 1000000 # Hacker tries to change amount to 1 Million!
# The ID must change if data changes, but let's see if the old signature works for new data
# (In a real scenario, the ID would change, making the signature fail immediately)
is_valid_tampered = tx.verify_transaction(shah_public_key)

if is_valid_tampered:
    print("❌ FAIL: Hacker succeeded!")
else:
    print("✅ SUCCESS: Hacker failed! Signature does not match tampered data.")