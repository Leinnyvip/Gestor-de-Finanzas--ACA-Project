import hashlib
import os

from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("Falta JWT_SECRET_KEY en el archivo .env")

ALGORITHM = "HS256"


def huella_password(password_hash: str) -> str:
    """Cambia cuando cambia la contraseña, invalidando tokens anteriores."""
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]