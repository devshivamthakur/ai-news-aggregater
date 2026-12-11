"""Enterprise security module with JWT refresh tokens, RBAC, and rate limiting."""

import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.config.settings import settings
from app.logging.logger import logger
from app.storage.cache import cache

# In-process fallback for one-time refresh-token consumption when Redis is not
# configured. Multi-worker deployments should use Redis so the check is shared.
_USED_REFRESH_JTI: dict[str, float] = {}
_USED_REFRESH_JTI_MAX = 10_000
_USED_REFRESH_LOCK = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def consume_refresh_jti(jti: str | None, exp: int | float | None) -> bool:
    """Mark a refresh-token id as used; return False when it was already used.

    With Redis this is an atomic ``SET NX EX`` shared across workers; without
    Redis an in-process expiring set is used as a best-effort fallback.
    """
    if not jti:
        # Legacy tokens issued before jti existed cannot be rotated. They are
        # still subject to account-state and password-change checks.
        return True

    ttl = max(1, int(exp - time.time())) if exp else 60 * 60 * 24 * 30
    key = f"refresh_used:{jti}"

    client = cache.client
    if client is not None:
        try:
            return bool(client.set(key, "1", nx=True, ex=ttl))
        except Exception as e:  # Redis outage must not lock everyone out
            logger.warning("Refresh-token revocation store unavailable: %s", e)

    now = time.time()
    with _USED_REFRESH_LOCK:
        if len(_USED_REFRESH_JTI) >= _USED_REFRESH_JTI_MAX:
            for used_jti, expires_at in list(_USED_REFRESH_JTI.items()):
                if expires_at <= now:
                    del _USED_REFRESH_JTI[used_jti]
        if _USED_REFRESH_JTI.get(jti, 0) > now:
            return False
        _USED_REFRESH_JTI[jti] = now + ttl
        return True


def hash_password(plain: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a password against a hash."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("ascii"))


def create_access_token(
    *, subject: str, role: str = "user", expires_delta: timedelta | None = None
) -> str:
    """Create a JWT access token with role claims."""
    issued_at = _now()
    expire = issued_at + (
        timedelta(minutes=settings.jwt.access_token_expire_minutes)
        if expires_delta is None
        else expires_delta
    )
    payload = {
        "sub": subject,
        "iat": int(issued_at.timestamp()),
        "exp": expire,
        "role": role,
        "type": "access",
    }
    return jwt.encode(
        payload,
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )


def create_refresh_token(*, subject: str) -> str:
    """Create a JWT refresh token with longer expiry and a unique id."""
    issued_at = _now()
    expire = issued_at + timedelta(days=settings.jwt.refresh_token_expire_days)
    payload = {
        "sub": subject,
        "iat": int(issued_at.timestamp()),
        "exp": expire,
        "jti": str(uuid.uuid4()),
        "type": "refresh",
    }
    return jwt.encode(
        payload,
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )


def decode_access_token(token: str) -> dict | None:
    """Decode and validate a JWT access token.

    Returns:
        dict with 'sub', 'role', 'exp' if valid, None otherwise.
    """
    try:
        data = jwt.decode(
            token,
            settings.jwt.secret_key,
            algorithms=[settings.jwt.algorithm],
        )
        if data.get("type") != "access":
            return None
        return data
    except JWTError:
        return None


def decode_refresh_token(token: str) -> dict | None:
    """Decode and validate a JWT refresh token.

    Returns:
        dict with 'sub', 'exp' if valid, None otherwise.
    """
    try:
        data = jwt.decode(
            token,
            settings.jwt.secret_key,
            algorithms=[settings.jwt.algorithm],
        )
        if data.get("type") != "refresh":
            return None
        return data
    except JWTError:
        return None


def token_predates_password_change(data: dict, user) -> bool:
    """Return True when a token was issued before the password last changed.

    Tokens without an ``iat`` claim are treated as stale once a password
    change timestamp exists, so password changes invalidate every previously
    issued access and refresh token.
    """
    changed_at = getattr(user, "password_changed_at", None)
    if not changed_at:
        return False
    if changed_at.tzinfo is None:
        changed_at = changed_at.replace(tzinfo=timezone.utc)
    issued_at = data.get("iat")
    if issued_at is None:
        return True
    return datetime.fromtimestamp(int(issued_at), tz=timezone.utc) < changed_at
