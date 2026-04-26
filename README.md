# AnonKeys - Secure Vault

AnonKeys is a secure, locally-stored password manager application built with Python and Tkinter. It uses strong encryption (`cryptography` library with Fernet) and PBKDF2HMAC for deriving keys from your Master Password, ensuring that your accounts are safely guarded.

## Features
- **Local Storage**: Your passwords never leave your device. They are stored locally in an encrypted SQLite database.
- **Strong Encryption**: Securely encrypts passwords using symmetric encryption.
- **Master Password Protection**: The vault is encrypted and unlocked using a single master key.
- **Password Generator**: Built-in cryptographically secure random password generator.
- **Export & Import**: Create securely encrypted `.json` backups of your vault and import them back if needed.
- **Modern UI**: Clean, dark-themed, responsive user interface.
- **Batch Actions**: Supports batch deletion and copying to clipboard.

## Requirements
- Python 3.7+
- `cryptography`

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/AnonKeys.git
   cd AnonKeys
   ```
2. Install the required dependencies:
   ```bash
   pip install cryptography
   ```

## Usage
Run the main graphical interface:
```bash
python gui.py
```
On first launch, enter a strong Master Password. This will initialize your encrypted vault. **Do not forget this password!** It is required to decrypt your vault, and there is no backdoor to recover it.

## Security Note
This application utilizes cryptographically secure random number generators (`secrets`) and modern key derivation functions. However, always ensure your operating system is secure and perform regular backups of your vault (using the Export tool).
