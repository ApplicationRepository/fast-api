"""密码哈希与 JWT 签发/验签。"""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"

password_hash = PasswordHash.recommended()  # Argon2（OWASP 现行推荐）


def hash_password(plain: str) -> str:
    return password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    expire = datetime.now(tz=UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        payload={"sub": str(user_id), "exp": expire},
        key=settings.secret_key,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    """验签并返回 payload；过期/伪造抛 jwt.PyJWTError。"""
    return jwt.decode(jwt=token, key=settings.secret_key, algorithms=[ALGORITHM])
