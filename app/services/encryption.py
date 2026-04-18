"""
AES-256 encryption for database connection strings.
Uses Fernet symmetric encryption (AES-128-CBC + HMAC-SHA256).
Key is derived from JWT_SECRET in settings.
"""
import base64
import hashlib
from cryptography.fernet import Fernet
from app.config import settings


def _get_fernet() -> Fernet:
    # Derive a 32-byte key from JWT_SECRET using SHA-256
    key_bytes = hashlib.sha256(settings.jwt_secret.encode()).digest()
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def encrypt(plain_text: str) -> str:
    """Encrypt a string. Returns base64-encoded ciphertext."""
    f = _get_fernet()
    return f.encrypt(plain_text.encode()).decode()


def decrypt(cipher_text: str) -> str:
    """Decrypt a string encrypted with encrypt()."""
    f = _get_fernet()
    return f.decrypt(cipher_text.encode()).decode()
