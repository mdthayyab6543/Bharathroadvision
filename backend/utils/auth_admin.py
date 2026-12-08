"""
backend/utils/auth_admin.py
---------------------------
Cryptographic and session utilities for administrator authentication.

- Constant-time secret comparison via hmac.compare_digest.
- Cryptographically signed JWT tokens via ADMIN_SESSION_SECRET.
- Session expiration and token decoding.
- Origin validation against configured CORS origins.
- In-memory rate limiting for login attempts (per IP, 5 attempts / min).
"""
from __future__ import annotations

import hmac
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import HTTPException, Request, Response, status

from backend.config import (
    ADMIN_SECRET_KEY,
    ADMIN_SESSION_EXPIRE_MINUTES,
    ADMIN_SESSION_SECRET,
    CORS_ORIGINS,
    ENVIRONMENT,
)

COOKIE_NAME = "admin_session"
JWT_ALGORITHM = "HS256"

# In-memory rate limiter: ip -> list of timestamps
_login_attempts: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_MAX_ATTEMPTS = 5
RATE_LIMIT_WINDOW_SECONDS = 60


def check_login_rate_limit(client_ip: str) -> None:
    """Enforce rate limiting for admin login attempts."""
    now = time.time()
    attempts = [t for t in _login_attempts[client_ip] if now - t < RATE_LIMIT_WINDOW_SECONDS]
    _login_attempts[client_ip] = attempts

    if len(attempts) >= RATE_LIMIT_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait 60 seconds before trying again.",
        )


def record_failed_login_attempt(client_ip: str) -> None:
    _login_attempts[client_ip].append(time.time())


def clear_login_attempts(client_ip: str) -> None:
    if client_ip in _login_attempts:
        del _login_attempts[client_ip]


def verify_admin_secret(candidate_secret: str) -> bool:
    """Constant-time verification of candidate secret against configured ADMIN_SECRET_KEY."""
    if not ADMIN_SECRET_KEY or not candidate_secret:
        return False
    return hmac.compare_digest(candidate_secret.strip(), ADMIN_SECRET_KEY.strip())


def create_admin_jwt() -> tuple[str, datetime]:
    """Create a signed JWT session token with expiration."""
    if not ADMIN_SESSION_SECRET:
        raise RuntimeError("ADMIN_SESSION_SECRET is not configured on the server.")

    now = datetime.now(timezone.utc)
    expire_time = now + timedelta(minutes=ADMIN_SESSION_EXPIRE_MINUTES)
    payload = {
        "sub": "admin",
        "role": "administrator",
        "iat": int(now.timestamp()),
        "exp": int(expire_time.timestamp()),
    }
    token = jwt.encode(payload, ADMIN_SESSION_SECRET, algorithm=JWT_ALGORITHM)
    return token, expire_time


def decode_admin_jwt(token: str) -> dict[str, Any]:
    """Decode and validate a session JWT. Raises HTTPException(401) on failure."""
    if not ADMIN_SESSION_SECRET:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Admin session secret is not configured.",
        )
    try:
        payload = jwt.decode(token, ADMIN_SESSION_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator session has expired. Please log in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator session token.",
        )


def set_admin_cookie(response: Response, token: str, expire_time: datetime) -> None:
    """Set HttpOnly, SameSite cookie with appropriate Secure flag based on environment."""
    is_prod = ENVIRONMENT == "production"
    max_age = int((expire_time - datetime.now(timezone.utc)).total_seconds())
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        max_age=max(max_age, 0),
        path="/",
    )


def clear_admin_cookie(response: Response) -> None:
    """Clear session cookie upon logout."""
    is_prod = ENVIRONMENT == "production"
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=is_prod,
        samesite="lax",
    )


def validate_admin_origin(request: Request) -> None:
    """
    Validate Origin / Referer header on state-changing requests to mitigate CSRF.
    GET/HEAD requests are read-only and skipped.
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    origin = request.headers.get("origin")
    if not origin:
        referer = request.headers.get("referer")
        if referer:
            # Parse scheme://host:port from referer
            from urllib.parse import urlparse
            parsed = urlparse(referer)
            origin = f"{parsed.scheme}://{parsed.netloc}"

    if origin:
        allowed = set(CORS_ORIGINS)
        # Normalize trailing slashes
        norm_origin = origin.rstrip("/")
        allowed_norm = {o.rstrip("/") for o in allowed}
        if norm_origin not in allowed_norm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Forbidden cross-origin request from origin '{origin}'.",
            )
