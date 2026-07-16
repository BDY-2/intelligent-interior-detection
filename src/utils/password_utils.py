"""bcrypt password hashing with transparent legacy SHA-256 migration."""

import hashlib
import hmac
import re
from dataclasses import dataclass

import bcrypt


LEGACY_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


@dataclass(frozen=True)
class PasswordCheck:
    valid: bool
    upgraded_hash: str | None = None


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_and_upgrade(password: str, stored_hash: str) -> PasswordCheck:
    encoded = password.encode("utf-8")
    if LEGACY_PATTERN.fullmatch(stored_hash or ""):
        candidate = hashlib.sha256(encoded).hexdigest()
        valid = hmac.compare_digest(candidate.lower(), stored_hash.lower())
        return PasswordCheck(valid, hash_password(password) if valid else None)
    try:
        return PasswordCheck(bcrypt.checkpw(encoded, stored_hash.encode("ascii")))
    except (ValueError, TypeError, UnicodeEncodeError):
        return PasswordCheck(False)


def verify_password(password: str, password_hash: str) -> bool:
    return verify_and_upgrade(password, password_hash).valid


def validate_password(password: str) -> str | None:
    if len(password) < 8:
        return "密码长度不能少于 8 位"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "密码必须同时包含字母和数字"
    return None
