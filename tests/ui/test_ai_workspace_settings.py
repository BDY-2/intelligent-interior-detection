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


def test_ai_workspace_is_evidence_oriented(qtbot, temp_db):
    workspace = AIAnalysisWorkspace(temp_db, secret_store=MemorySecretStore())
    qtbot.addWidget(workspace)
    assert workspace.evidence_panel.objectName() == "EvidencePanel"
    assert workspace.conclusion_panel.objectName() == "ConclusionPanel"
    assert workspace.tool_panel.objectName() == "ToolRecordPanel"
    assert workspace.settings_button.property("variant") == "ghost"
    assert workspace.run_button.property("variant") == "primary"
    assert workspace.question.accessibleName() == "质量分析问题"
