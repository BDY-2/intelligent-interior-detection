from ui.ai_analysis_workspace import AIAnalysisWorkspace


class MemorySecretStore:
    def __init__(self):
        self.values = {}

    def get(self, name):
        return self.values.get(name)

    def set(self, name, value):
        self.values[name] = value


class FakeRAGService:
    def __init__(self):
        self.api_key = None

    def set_api_key(self, key):
        self.api_key = key

    def is_ready(self):
        return bool(self.api_key)


def test_ai_workspace_saves_keys_to_secret_store(qtbot, temp_db):
    store = MemorySecretStore()
    rag_service = FakeRAGService()
    workspace = AIAnalysisWorkspace(
        temp_db, rag_service=rag_service, secret_store=store
    )
    qtbot.addWidget(workspace)

    workspace.configure_keys("llm-secret", "embedding-secret")

    assert store.values == {
        "deepseek_api_key": "llm-secret",
        "embedding_api_key": "embedding-secret",
    }
    assert workspace.orchestrator.is_configured()
    assert rag_service.api_key == "embedding-secret"
    assert workspace.api_status.property("state") == "ready"
    assert "大模型 已配置" in workspace.api_status.text()


def test_ai_workspace_is_evidence_oriented(qtbot, temp_db):
    workspace = AIAnalysisWorkspace(temp_db, secret_store=MemorySecretStore())
    qtbot.addWidget(workspace)
    assert workspace.evidence_panel.objectName() == "EvidencePanel"
    assert workspace.conclusion_panel.objectName() == "ConclusionPanel"
    assert workspace.tool_panel.objectName() == "ToolRecordPanel"
    assert workspace.settings_button.property("variant") == "ghost"
    assert workspace.run_button.property("variant") == "primary"
    assert workspace.question.accessibleName() == "质量分析问题"
    assert workspace.api_status.property("state") == "warning"
    assert "大模型 未配置" in workspace.api_status.text()
