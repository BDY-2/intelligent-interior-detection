import json

from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtCore import Qt

from security.secret_store import SecretStore
from services.agent_service import AgentOrchestrator
from tasks.managed_task import ManagedTask
from ui_system.effects import apply_soft_shadow
from ui_system.feedback import FeedbackLevel, InlineFeedback
from ui_system.page_header import PageHeader
from ui_system.responsive import ResponsiveMetrics
from ui_system.responsive_layout import apply_panel_layout, apply_workspace_layout
from ui_system.tokens import SPACING
from ui_system.widgets.buttons import GhostButton, PrimaryButton, SecondaryButton


class AIAnalysisWorkspace(QWidget):
    """Evidence-oriented quality analysis workbench, not a chat surface."""
    def __init__(self, db, rag_service=None, secret_store=None, parent=None):
        super().__init__(parent); self.orchestrator = AgentOrchestrator(db, rag_service=rag_service); self.store = secret_store or SecretStore(); self.task = ManagedTask(self); self.last_request = None
        self.orchestrator.set_api_key(self.store.get("deepseek_api_key") or ""); self.orchestrator.set_embed_key(self.store.get("embedding_api_key") or "")
        self._build(); self.task.succeeded.connect(self._done); self.task.failed.connect(self._failed); self.task.finished.connect(self._finished)

    def _build(self):
        root = QVBoxLayout(self)
        self.root_layout = root
        root.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        root.setSpacing(SPACING.md)
        root.addWidget(
            PageHeader(
                "质量分析工作台",
                "基于检测数据、质量标准和工具结果形成可追溯结论",
            )
        )
        root.addWidget(self._build_question_panel())
        self.feedback = InlineFeedback()
        root.addWidget(self.feedback)
        root.addWidget(self._build_analysis_content(), 1)

    def _build_question_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("AnalysisQuestionPanel")
        panel.setProperty("panel", True)
        layout = QVBoxLayout(panel)
        self.question_panel_layout = layout
        layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        layout.setSpacing(SPACING.sm)

        controls = QHBoxLayout()
        controls.setSpacing(SPACING.sm)
        controls.addWidget(QLabel("分析角色"))
        self.agent = QComboBox()
        for item in self.orchestrator.get_agent_list():
            self.agent.addItem(item["display"], item["name"])
        controls.addWidget(self.agent)
        controls.addStretch()
        self.api_status = QLabel()
        self.api_status.setObjectName("AnalysisApiStatus")
        controls.addWidget(self.api_status)
        self.settings_button = GhostButton("API 设置")
        self.settings_button.clicked.connect(self._open_key_settings)
        controls.addWidget(self.settings_button)
        self.cancel_button = SecondaryButton("取消")
        self.cancel_button.clicked.connect(self.task.cancel)
        self.cancel_button.setEnabled(False)
        controls.addWidget(self.cancel_button)
        self.run_button = PrimaryButton("开始分析")
        self.run_button.clicked.connect(self.submit)
        controls.addWidget(self.run_button)
        layout.addLayout(controls)

        self.question = QPlainTextEdit()
        self.question.setAccessibleName("质量分析问题")
        self.question.setPlaceholderText(
            "输入质量问题，例如：分析本周双装饰线 NG 的主要工位与变化趋势"
        )
        self.question.setMaximumHeight(96)
        layout.addWidget(self.question)
        self._refresh_api_status()
        apply_soft_shadow(panel, blur_radius=22, y_offset=5, alpha=18)
        return panel

    def _build_analysis_content(self) -> QSplitter:
        splitter = QSplitter(Qt.Horizontal)
        self.analysis_splitter = splitter
        splitter.setChildrenCollapsible(False)

        self.evidence = QPlainTextEdit()
        self.evidence.setReadOnly(True)
        self.evidence.setPlaceholderText("运行分析后，数据与知识依据将显示在这里")
        self.evidence_panel = self._make_text_panel(
            "数据与知识证据",
            "展示用于支撑结论的查询结果与知识来源",
            "EvidencePanel",
            self.evidence,
        )
        splitter.addWidget(self.evidence_panel)

        result_column = QWidget()
        result_layout = QVBoxLayout(result_column)
        self.result_column_layout = result_layout
        result_layout.setContentsMargins(0, 0, 0, 0)
        result_layout.setSpacing(SPACING.md)
        self.conclusion = QPlainTextEdit()
        self.conclusion.setReadOnly(True)
        self.conclusion.setPlaceholderText("分析完成后，结论与现场建议将显示在这里")
        self.conclusion_panel = self._make_text_panel(
            "分析结论",
            "结论需结合现场复核，不替代质量责任人的最终判断",
            "ConclusionPanel",
            self.conclusion,
        )
        result_layout.addWidget(self.conclusion_panel, 1)

        self.tools = QPlainTextEdit()
        self.tools.setReadOnly(True)
        self.tools.setMaximumHeight(140)
        self.tools.setPlaceholderText("本次尚未调用工具")
        self.tool_panel = self._make_text_panel(
            "工具执行记录",
            "记录数据查询、知识检索和外部工具返回",
            "ToolRecordPanel",
            self.tools,
        )
        result_layout.addWidget(self.tool_panel)
        splitter.addWidget(result_column)
        splitter.setStretchFactor(0, 40)
        splitter.setStretchFactor(1, 60)
        splitter.setSizes([420, 760])
        return splitter

    @staticmethod
    def _make_text_panel(
        title: str,
        description: str,
        object_name: str,
        editor: QPlainTextEdit,
    ) -> QFrame:
        panel = QFrame()
        panel.setObjectName(object_name)
        panel.setProperty("panel", True)
        layout = QVBoxLayout(panel)
        panel._responsive_layout = layout
        layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.lg)
        layout.setSpacing(SPACING.xs)
        title_label = QLabel(title)
        title_label.setProperty("role", "sectionTitle")
        layout.addWidget(title_label)
        detail = QLabel(description)
        detail.setProperty("muted", True)
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addWidget(editor, 1)
        apply_soft_shadow(panel, blur_radius=22, y_offset=5, alpha=18)
        return panel

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        apply_workspace_layout(self.root_layout, metrics)
        apply_panel_layout(self.question_panel_layout, metrics, dense=True)
        self.result_column_layout.setSpacing(metrics.content_gap)
        self.question.setMaximumHeight(116 if metrics.body_font >= 16 else 104)
        self.tools.setMaximumHeight(168 if metrics.body_font >= 16 else 148)
        for panel in (self.evidence_panel, self.conclusion_panel, self.tool_panel):
            apply_panel_layout(panel._responsive_layout, metrics, dense=False)

    def submit(self):
        question = self.question.toPlainText().strip()
        if not question: self.feedback.set_message(FeedbackLevel.WARNING, "请输入质量问题"); return
        if not self.orchestrator.is_configured(): self.feedback.set_message(FeedbackLevel.ERROR, "API Key 未配置", "质量分析当前不可执行", "点击本页的“API 设置”录入 DeepSeek Key"); return
        self.last_request = (question, self.agent.currentData()); self.run_button.setEnabled(False); self.cancel_button.setEnabled(True); self.feedback.set_message(FeedbackLevel.INFO, "分析正在运行", "数据查询和网络请求在后台执行")
        self.task.start(lambda: self.orchestrator.chat(question, self.agent.currentData(), []))

    def configure_keys(self, llm_key: str, embedding_key: str = "") -> None:
        self.store.set("deepseek_api_key", llm_key.strip())
        self.store.set("embedding_api_key", embedding_key.strip())
        self.orchestrator.set_api_key(llm_key.strip())
        self.orchestrator.set_embed_key(embedding_key.strip())
        if hasattr(self, "api_status"):
            self._refresh_api_status()

    def _refresh_api_status(self) -> None:
        llm_ready = self.orchestrator.is_configured()
        embedding_ready = bool(self.orchestrator.embed_key)
        self.api_status.setText(
            f"大模型 {'已配置' if llm_ready else '未配置'}  ·  "
            f"向量 {'已配置' if embedding_ready else '未配置'}"
        )
        self.api_status.setProperty(
            "state", "ready" if llm_ready and embedding_ready else "warning"
        )
        self.api_status.style().unpolish(self.api_status)
        self.api_status.style().polish(self.api_status)

    def _open_key_settings(self):
        dialog = QDialog(self); dialog.setWindowTitle("质量分析 API 设置"); dialog.setFixedWidth(560)
        form = QFormLayout(dialog)
        llm_base = QLineEdit("https://api.deepseek.com"); llm_base.setReadOnly(True)
        llm_model = QLineEdit("deepseek-chat"); llm_model.setReadOnly(True)
        embed_base = QLineEdit("https://api.siliconflow.cn/v1"); embed_base.setReadOnly(True)
        embed_model = QLineEdit("BAAI/bge-large-zh-v1.5"); embed_model.setReadOnly(True)
        llm = QLineEdit(); llm.setEchoMode(QLineEdit.Password); llm.setPlaceholderText("输入 DeepSeek API Key")
        llm.setText(self.store.get("deepseek_api_key") or "")
        embedding = QLineEdit(); embedding.setEchoMode(QLineEdit.Password); embedding.setPlaceholderText("输入 SiliconFlow API Key")
        embedding.setText(self.store.get("embedding_api_key") or "")
        form.addRow("大模型地址", llm_base); form.addRow("大模型", llm_model)
        form.addRow("DeepSeek Key", llm)
        form.addRow("向量地址", embed_base); form.addRow("向量模型", embed_model)
        form.addRow("SiliconFlow Key", embedding)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if dialog.exec_():
            key = llm.text().strip()
            if not key:
                self.feedback.set_message(FeedbackLevel.WARNING, "API Key 未保存", "分析 Key 不能为空")
                return
            self.configure_keys(key, embedding.text().strip())
            self.feedback.set_message(FeedbackLevel.SUCCESS, "API Key 已安全保存", "凭据已写入 Windows 凭据库")

    def _done(self, result):
        if result.get("error"): self.feedback.set_message(FeedbackLevel.ERROR, "分析失败", result["error"], "检查 API、MCP 和网络后重试"); return
        self.conclusion.setPlainText(result.get("reply", "")); calls = result.get("tool_calls", []); self.tools.setPlainText("\n".join(f"{item.get('tool','tool')}: {json.dumps(item.get('result',{}),ensure_ascii=False)}" for item in calls) or "本次未调用工具"); self.evidence.setPlainText("工具调用和知识检索结果已记录在右侧；结论需结合现场复核。")
        self.feedback.set_message(FeedbackLevel.SUCCESS, "分析完成")
    def _failed(self, error): self.feedback.set_message(FeedbackLevel.ERROR, "分析任务失败", error.message, error.recovery)
    def _finished(self): self.run_button.setEnabled(True); self.cancel_button.setEnabled(False)
    def refresh(self): pass
    def shutdown(self): return self.task.shutdown()
