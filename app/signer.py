from pathlib import Path
from typing import Optional
import logging
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256
from .config import settings

logger = logging.getLogger("signer")

def sign_file_pycrypto(file_path: str, private_key_path: Optional[str] = None) -> str:
    private_key_path = private_key_path or settings.PRIVATE_KEY_PATH
    with open(private_key_path, "rb") as f:
        key = RSA.import_key(f.read())
    
    with open(file_path, "rb") as f:
        data = f.read()
    
    h = SHA256.new(data)
    signature = pkcs1_15.new(key).sign(h)
    
    sig_path = f"{file_path}.sig"
    with open(sig_path, "wb") as f:
        f.write(signature)
    
    return sig_path

def verify_file_pycrypto(file_path: str, signature_path: str, public_key_path: Optional[str] = None) -> bool:
    public_key_path = public_key_path or settings.PUBLIC_KEY_PATH
    with open(public_key_path, "rb") as f:
        pub = RSA.import_key(f.read())
    
    with open(file_path, "rb") as f:
        data = f.read()
    
    with open(signature_path, "rb") as f:
        signature = f.read()
    
    h = SHA256.new(data)
    try:
        pkcs1_15.new(pub).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False