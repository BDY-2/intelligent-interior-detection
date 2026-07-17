import json

from security.secret_store import SecretStore


class MemoryBackend:
    def __init__(self):
        self.values = {}

    def get_password(self, service, name):
        return self.values.get((service, name))

    def set_password(self, service, name, value):
        self.values[(service, name)] = value

    def delete_password(self, service, name):
        self.values.pop((service, name), None)


def test_secret_store_round_trip_without_plaintext_file():
    store = SecretStore(MemoryBackend())
    store.set("deepseek_api_key", "sk-private")
    assert store.get("deepseek_api_key") == "sk-private"
    store.delete("deepseek_api_key")
    assert store.get("deepseek_api_key") is None


def test_plaintext_config_is_migrated_and_deleted(tmp_path):
    config = tmp_path / "api_key.json"
    config.write_text(json.dumps({"deepseek_api_key": "sk-old"}), encoding="utf-8")
    store = SecretStore(MemoryBackend())
    store.migrate_plaintext(config)
    assert store.get("deepseek_api_key") == "sk-old"
    assert not config.exists()


def test_placeholder_keys_are_never_reported_as_configured(tmp_path):
    backend = MemoryBackend()
    store = SecretStore(backend)
    store.set("deepseek_api_key", "YOUR_DEEPSEEK_API_KEY_HERE")
    assert store.get("deepseek_api_key") is None

    config = tmp_path / "api_key.json"
    config.write_text(
        json.dumps({"embedding_api_key": "YOUR_SILICONFLOW_API_KEY_HERE"}),
        encoding="utf-8",
    )
    assert store.migrate_plaintext(config)
    assert store.get("embedding_api_key") is None


def test_legacy_config_can_be_imported_without_deleting_it(tmp_path):
    backend = MemoryBackend()
    store = SecretStore(backend)
    config = tmp_path / "api_key.json"
    config.write_text(
        json.dumps({"deepseek_api_key": "sk-legacy-real"}), encoding="utf-8"
    )
    assert store.import_plaintext(config)
    assert store.get("deepseek_api_key") == "sk-legacy-real"
    assert config.exists()
