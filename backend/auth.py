
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash


# =====================================
# JWT CONFIGURATION
# =====================================

SECRET_KEY = os.getenv("SECRET_KEY")

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

password_hasher = PasswordHash.recommended()


# =====================================
# PASSWORD HASHING
# =====================================

def hash_password(password: str) -> str:
    """Hash a password using Argon2."""
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """Verify a password against its hash."""
    return password_hasher.verify(
        plain_password,
        hashed_password
    )


# =====================================
# CREATE JWT TOKEN
# =====================================

def create_access_token(user_id: int) -> str:
    """Create a signed JWT for a user."""

    if not SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is missing from environment variables."
        )

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expires
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# =====================================
# VERIFY JWT TOKEN
# =====================================

def decode_access_token(token: str) -> int | None:
    """Decode a JWT and return the user ID."""

    if not SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is missing from environment variables."
        )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if user_id is None:
            return None

        return int(user_id)

    except (JWTError, ValueError, TypeError):
        return None
