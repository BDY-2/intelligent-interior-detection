from __future__ import annotations

import json
from pathlib import Path


SERVICE_NAME = "IntelligentInteriorDetection/v0.3"
ALLOWED_KEYS = {"deepseek_api_key", "embedding_api_key"}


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
        return self._backend.get_password(SERVICE_NAME, name)

    def set(self, name: str, value: str) -> None:
        self._validate_name(name)
        if value:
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
        data = json.loads(source.read_text(encoding="utf-8"))
        for name in ALLOWED_KEYS:
            value = data.get(name)
            if value:
                self.set(name, str(value))
        source.unlink()
        return True
