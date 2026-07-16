from ui.ai_analysis_workspace import AIAnalysisWorkspace


class MemorySecretStore:
    def __init__(self):
        self.values = {}

    def get(self, name):
        return self.values.get(name)

    def set(self, name, value):
        self.values[name] = value


def test_ai_workspace_saves_keys_to_secret_store(qtbot, temp_db):
    store = MemorySecretStore()
    workspace = AIAnalysisWorkspace(temp_db, secret_store=store)
    qtbot.addWidget(workspace)

    workspace.configure_keys("llm-secret", "embedding-secret")

    assert store.values == {
        "deepseek_api_key": "llm-secret",
        "embedding_api_key": "embedding-secret",
    }
    assert workspace.orchestrator.is_configured()
