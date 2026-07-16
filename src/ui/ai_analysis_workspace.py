import json

from PyQt5.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt

from security.secret_store import SecretStore
from services.agent_service import AgentOrchestrator
from tasks.managed_task import ManagedTask
from ui_system.feedback import FeedbackLevel, InlineFeedback
from ui_system.page_header import PageHeader
from ui_system.widgets.buttons import PrimaryButton, SecondaryButton


class AIAnalysisWorkspace(QWidget):
    """Evidence-oriented quality analysis workbench, not a chat surface."""
    def __init__(self, db, rag_service=None, secret_store=None, parent=None):
        super().__init__(parent); self.orchestrator = AgentOrchestrator(db, rag_service=rag_service); self.store = secret_store or SecretStore(); self.task = ManagedTask(self); self.last_request = None
        self.orchestrator.set_api_key(self.store.get("deepseek_api_key") or ""); self.orchestrator.set_embed_key(self.store.get("embedding_api_key") or "")
        self._build(); self.task.succeeded.connect(self._done); self.task.failed.connect(self._failed); self.task.finished.connect(self._finished)

    def _build(self):
        root = QVBoxLayout(self); root.setContentsMargins(16, 14, 16, 14); root.setSpacing(10); root.addWidget(PageHeader("质量分析工作台", "基于检测数据、质量标准和工具结果形成可追溯结论"))
        controls = QHBoxLayout(); controls.addWidget(QLabel("分析角色")); self.agent = QComboBox()
        for item in self.orchestrator.get_agent_list(): self.agent.addItem(item["display"], item["name"])
        controls.addWidget(self.agent); controls.addStretch(); self.settings_button = SecondaryButton("API 设置"); self.settings_button.clicked.connect(self._open_key_settings); controls.addWidget(self.settings_button); self.run_button = PrimaryButton("开始分析"); self.run_button.clicked.connect(self.submit); controls.addWidget(self.run_button); self.cancel_button = SecondaryButton("取消"); self.cancel_button.clicked.connect(self.task.cancel); self.cancel_button.setEnabled(False); controls.addWidget(self.cancel_button); root.addLayout(controls)
        self.question = QPlainTextEdit(); self.question.setPlaceholderText("输入需要回答的质量问题，例如：分析本周双装饰线 NG 的主要工位和趋势"); self.question.setMaximumHeight(90); root.addWidget(self.question)
        self.feedback = InlineFeedback(); root.addWidget(self.feedback)
        splitter = QSplitter(Qt.Horizontal); evidence_box = QWidget(); evidence_layout = QVBoxLayout(evidence_box); evidence_layout.setContentsMargins(0,0,0,0); evidence_layout.addWidget(QLabel("数据与知识证据")); self.evidence = QPlainTextEdit(); self.evidence.setReadOnly(True); evidence_layout.addWidget(self.evidence); splitter.addWidget(evidence_box)
        result_box = QWidget(); result_layout = QVBoxLayout(result_box); result_layout.setContentsMargins(0,0,0,0); result_layout.addWidget(QLabel("分析结论")); self.conclusion = QPlainTextEdit(); self.conclusion.setReadOnly(True); result_layout.addWidget(self.conclusion); result_layout.addWidget(QLabel("工具执行记录")); self.tools = QPlainTextEdit(); self.tools.setReadOnly(True); self.tools.setMaximumHeight(150); result_layout.addWidget(self.tools); splitter.addWidget(result_box); splitter.setSizes([420, 760]); root.addWidget(splitter, 1)

    def submit(self):
        question = self.question.toPlainText().strip()
        if not question: self.feedback.set_message(FeedbackLevel.WARNING, "请输入质量问题"); return
        if not self.orchestrator.is_configured(): self.feedback.set_message(FeedbackLevel.ERROR, "API Key 未配置", "质量分析当前不可执行", "请在系统凭据库中配置 deepseek_api_key"); return
        self.last_request = (question, self.agent.currentData()); self.run_button.setEnabled(False); self.cancel_button.setEnabled(True); self.feedback.set_message(FeedbackLevel.INFO, "分析正在运行", "数据查询和网络请求在后台执行")
        self.task.start(lambda: self.orchestrator.chat(question, self.agent.currentData(), []))

    def configure_keys(self, llm_key: str, embedding_key: str = "") -> None:
        self.store.set("deepseek_api_key", llm_key.strip())
        self.store.set("embedding_api_key", embedding_key.strip())
        self.orchestrator.set_api_key(llm_key.strip())
        self.orchestrator.set_embed_key(embedding_key.strip())

    def _open_key_settings(self):
        dialog = QDialog(self); dialog.setWindowTitle("质量分析 API 设置"); dialog.setFixedWidth(440)
        form = QFormLayout(dialog); llm = QLineEdit(); llm.setEchoMode(QLineEdit.Password); llm.setPlaceholderText("输入 DeepSeek API Key")
        embedding = QLineEdit(); embedding.setEchoMode(QLineEdit.Password); embedding.setPlaceholderText("可留空，默认使用同一 Key")
        form.addRow("分析 Key", llm); form.addRow("向量 Key", embedding)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if dialog.exec_():
            key = llm.text().strip()
            if not key:
                self.feedback.set_message(FeedbackLevel.WARNING, "API Key 未保存", "分析 Key 不能为空")
                return
            self.configure_keys(key, embedding.text().strip() or key)
            self.feedback.set_message(FeedbackLevel.SUCCESS, "API Key 已安全保存", "凭据已写入 Windows 凭据库")

    def _done(self, result):
        if result.get("error"): self.feedback.set_message(FeedbackLevel.ERROR, "分析失败", result["error"], "检查 API、MCP 和网络后重试"); return
        self.conclusion.setPlainText(result.get("reply", "")); calls = result.get("tool_calls", []); self.tools.setPlainText("\n".join(f"{item.get('tool','tool')}: {json.dumps(item.get('result',{}),ensure_ascii=False)}" for item in calls) or "本次未调用工具"); self.evidence.setPlainText("工具调用和知识检索结果已记录在右侧；结论需结合现场复核。")
        self.feedback.set_message(FeedbackLevel.SUCCESS, "分析完成")
    def _failed(self, error): self.feedback.set_message(FeedbackLevel.ERROR, "分析任务失败", error.message, error.recovery)
    def _finished(self): self.run_button.setEnabled(True); self.cancel_button.setEnabled(False)
    def refresh(self): pass
    def shutdown(self): return self.task.shutdown()
