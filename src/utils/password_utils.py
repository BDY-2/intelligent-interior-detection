"""密码工具 — SHA-256 哈希与验证"""

import hashlib


def hash_password(password: str) -> str:
    """对密码做 SHA-256 哈希，返回 64 位十六进制字符串"""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    """验证密码是否匹配哈希值"""
    return hash_password(password) == password_hash
