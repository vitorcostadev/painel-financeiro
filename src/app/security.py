import os
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

SECRET_KEY = os.environ.get("SECRET_KEY", "")
EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
ALGORITHM = os.environ.get("ALGORITHM", "HS256")

pass_hash = PasswordHash.recommended()

DUMMY_HASH = pass_hash.hash("tatirando")

def get_password_hash(password: str) -> str:
    return pass_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pass_hash.verify(plain_password, hashed_password)

def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
    token_version: int = 0,
) -> str:
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=EXPIRE_MINUTES)
    )
    
    to_encode = {
        "sub": str(subject),
        "exp": expire,
        "ver": token_version,
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)