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
