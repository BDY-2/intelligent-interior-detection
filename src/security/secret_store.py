from __future__ import annotations

import json
from pathlib import Path


SERVICE_NAME = "IntelligentInteriorDetection/v0.3"
ALLOWED_KEYS = {"deepseek_api_key", "embedding_api_key"}
PLACEHOLDER_PREFIXES = ("YOUR_", "PLACEHOLDER", "CHANGEME", "REPLACE_ME")


def is_usable_secret(value: str | None) -> bool:
    normalized = (value or "").strip()
    if not normalized:
        return False
    return not normalized.upper().startswith(PLACEHOLDER_PREFIXES)


class SecretStore:
    def __init__(self, backend=None):
        if backend is None:
            import keyring
            backend = keyring
        self._backend = backend

    @staticmethod
    def _validate_name(name: str) -> None:
        if name not in ALLOWED_KEYS:
            raise ValueError(f"Unsupported secret name: {name}")

    def get(self, name: str) -> str | None:
        self._validate_name(name)
        value = self._backend.get_password(SERVICE_NAME, name)
        return value if is_usable_secret(value) else None

    def set(self, name: str, value: str) -> None:
        self._validate_name(name)
        if is_usable_secret(value):
            self._backend.set_password(SERVICE_NAME, name, value)
        else:
            self.delete(name)

    def delete(self, name: str) -> None:
        self._validate_name(name)
        try:
            self._backend.delete_password(SERVICE_NAME, name)
        except Exception as exc:
            if exc.__class__.__name__ not in {"PasswordDeleteError", "KeyError"}:
                raise

    def migrate_plaintext(self, path: str | Path) -> bool:
        source = Path(path)
        if not source.exists():
            return False
        self.import_plaintext(source)
        source.unlink()
        return True

    def import_plaintext(self, path: str | Path) -> bool:
        """Import usable legacy secrets without deleting or overwriting the source."""
        source = Path(path)
        if not source.exists():
            return False
        data = json.loads(source.read_text(encoding="utf-8"))
        imported = False
        for name in ALLOWED_KEYS:
            value = data.get(name)
            if self.get(name) is None and is_usable_secret(value):
                self.set(name, str(value))
                imported = True
        return imported
