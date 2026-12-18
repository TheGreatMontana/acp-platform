"""Cryptographic, password hashing (Argon2id), AEAD field encryption, TOTP MFA, and audit hash-chaining utilities."""
import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timezone

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet

from app.core.config import get_settings

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def _get_fernet() -> Fernet:
    settings = get_settings()
    if settings.encryption_key:
        return Fernet(settings.encryption_key.encode("utf-8"))
    # Deterministic dev-only derivation from secret_key; production must set UACP_ENCRYPTION_KEY
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_field(plaintext: str) -> str:
    if plaintext is None:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_field(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def generate_public_case_number() -> str:
    """Non-sequential public reference number (does not leak submission count or order)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    part = "".join(secrets.choice(alphabet) for _ in range(8))
    year = utc_now().year
    return f"UACP-{year}-{part}"


def generate_tracking_secret() -> str:
    """High-entropy (>=128-bit) one-time tracking secret for anonymous applicants."""
    return secrets.token_urlsafe(18)


def hash_tracking_secret(secret: str) -> str:
    """Salted Argon2id hash — tracking secret is NEVER stored in plaintext."""
    return _ph.hash(secret)


def verify_tracking_secret(secret: str, secret_hash: str) -> bool:
    return verify_password(secret, secret_hash)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    settings = get_settings()
    return hmac.new(settings.secret_key.encode("utf-8"), token.encode("utf-8"), hashlib.sha256).hexdigest()


def hash_ip(ip: str | None) -> str:
    if not ip:
        return "none"
    settings = get_settings()
    return hmac.new(settings.secret_key.encode("utf-8"), ip.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def verify_totp_code(secret_b32: str, code: str) -> bool:
    totp = pyotp.TOTP(secret_b32)
    return bool(totp.verify(code.strip(), valid_window=1))


def compute_audit_entry_hash(
    prev_hash: str,
    organization_id: str,
    actor_user_id: str | None,
    actor_role: str,
    action: str,
    object_type: str,
    object_id: str,
    outcome: str,
    created_at_iso: str,
) -> str:
    payload = "|".join([
        prev_hash,
        organization_id,
        actor_user_id or "anonymous",
        actor_role,
        action,
        object_type,
        object_id,
        outcome,
        created_at_iso,
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
