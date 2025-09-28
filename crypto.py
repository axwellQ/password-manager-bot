# crypto.py
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

def get_key_from_password(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key

def encrypt_data(data: str, password: str) -> tuple[bytes, bytes]:
    salt = os.urandom(16)
    key = get_key_from_password(password, salt)
    f = Fernet(key)
    encrypted = f.encrypt(data.encode())
    return encrypted, salt

def decrypt_data(encrypted_data: bytes, salt: bytes, password: str) -> str:
    key = get_key_from_password(password, salt)
    f = Fernet(key)
    decrypted = f.decrypt(encrypted_data)
    return decrypted.decode()