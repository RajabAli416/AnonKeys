import os
import sqlite3
import base64
from pathlib import Path
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.fernet import Fernet
import string
import secrets

# Configuration
DB_DIR = Path(os.getenv('APPDATA')) / "AnonKeys"
DB_PATH = DB_DIR / "vault.db"

def initialize_db():
    """Create the database and folder if they don't exist."""
    DB_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            extra_info TEXT
        )
    ''')
    # Store the salt for key derivation if not present
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS security (
            key_name TEXT PRIMARY KEY,
            value BLOB
        )
    ''')
    
    cursor.execute("SELECT value FROM security WHERE key_name = 'salt'")
    if not cursor.fetchone():
        salt = os.urandom(16)
        cursor.execute("INSERT INTO security (key_name, value) VALUES (?, ?)", ('salt', salt))
    
    conn.commit()
    conn.close()

def get_cipher(master_password):
    """Derive a cryptographic key from the master password."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM security WHERE key_name = 'salt'")
    salt = cursor.fetchone()[0]
    conn.close()

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(master_password.encode()))
    return Fernet(key)

def generate_password(length=16):
    """Generate a high-entropy random password."""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))

def add_account(master_password, platform, username, password, extra_info):
    cipher = get_cipher(master_password)
    encrypted_pw = cipher.encrypt(password.encode()).decode()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO accounts (platform, username, password, extra_info) VALUES (?, ?, ?, ?)",
        (platform, username, encrypted_pw, extra_info)
    )
    conn.commit()
    conn.close()

def get_all_accounts(master_password):
    cipher = get_cipher(master_password)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, platform, username, password, extra_info FROM accounts")
    rows = cursor.fetchall()
    conn.close()
    
    decrypted_accounts = []
    for row in rows:
        try:
            dec_pw = cipher.decrypt(row[3].encode()).decode()
            decrypted_accounts.append({
                'id': row[0],
                'platform': row[1],
                'username': row[2],
                'password': dec_pw,
                'extra_info': row[4]
            })
        except Exception:
            # This happens if the master password is wrong
            return None
    return decrypted_accounts

def delete_account(account_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
    conn.commit()
    conn.close()

def update_account(master_password, account_id, platform, username, password, extra_info):
    cipher = get_cipher(master_password)
    encrypted_pw = cipher.encrypt(password.encode()).decode()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE accounts SET platform=?, username=?, password=?, extra_info=? WHERE id=?",
        (platform, username, encrypted_pw, extra_info, account_id)
    )
    conn.commit()
    conn.close()

def change_master_password(old_password, new_password):
    """Decrypts all records with old key and re-encrypts with new key."""
    # 1. Get all current records
    old_accounts = get_all_accounts(old_password)
    if old_accounts is None:
        return False # Auth failed
        
    # 2. Generate new salt and key
    new_salt = os.urandom(16)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=new_salt,
        iterations=480000,
    )
    new_key = base64.urlsafe_b64encode(kdf.derive(new_password.encode()))
    new_cipher = Fernet(new_key)
    
    # 3. Re-encrypt everything
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Update salt in DB
    cursor.execute("UPDATE security SET value = ? WHERE key_name = 'salt'", (new_salt,))
    
    # Update all passwords
    for acc in old_accounts:
        new_enc_pw = new_cipher.encrypt(acc['password'].encode()).decode()
        cursor.execute("UPDATE accounts SET password = ? WHERE id = ?", (new_enc_pw, acc['id']))
        
    conn.commit()
    conn.close()
    return True

def wipe_vault():
    """Deletes the database directory to start fresh."""
    if DB_PATH.exists():
        os.remove(DB_PATH)
    initialize_db()
