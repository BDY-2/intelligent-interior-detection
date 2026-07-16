"""AI 分析 Tab — 多 Agent 对话面板，对接本地 MCP Server"""

import json
import os
import logging
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QLineEdit, QScrollArea, QSplitter, QFrame,
    QMessageBox, QDialog, QFormLayout, QComboBox,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCursor

from database.db_manager import DatabaseManager
from services.agent_service import AgentOrchestrator
from ui.styles import get_scale

log = logging.getLogger("ai_tab")


class ApiKeyDialog(QDialog):
    def __init__(self, parent=None, llm_key: str = "", embed_key: str = ""):
        super().__init__(parent)
        self.llm_key = llm_key
        self.embed_key = embed_key
        self._init_ui()

    def _init_ui(self):
        s = get_scale()
        self.setWindowTitle("配置 API Key")
        self.setFixedSize(int(520 * s), int(360 * s))
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setSpacing(int(12 * s))
        layout.setContentsMargins(int(24 * s), int(20 * s), int(24 * s), int(20 * s))

        # LLM Key
        layout.addWidget(QLabel("LLM API Key (DeepSeek)"))
        hint1 = QLabel("<a href='https://platform.deepseek.com/api_keys'>获取 DeepSeek Key</a>")
        hint1.setOpenExternalLinks(True)
        layout.addWidget(hint1)
        self.input_llm_key = QLineEdit()
        self.input_llm_key.setEchoMode(QLineEdit.Password)
        self.input_llm_key.setPlaceholderText("sk-...")
        if self.llm_key:
            self.input_llm_key.setText(self.llm_key)
        layout.addWidget(self.input_llm_key)

        layout.addSpacing(int(8 * s))

        # Embedding Key
        layout.addWidget(QLabel("向量模型 API Key (Embedding)"))
        hint2 = QLabel("<a href='https://platform.deepseek.com/api_keys'>获取 Embedding Key</a>（可与 LLM 共用）")
        hint2.setOpenExternalLinks(True)
        layout.addWidget(hint2)
        self.input_embed_key = QLineEdit()
        self.input_embed_key.setEchoMode(QLineEdit.Password)
        self.input_embed_key.setPlaceholderText("留空则使用 LLM Key")
        if self.embed_key:
            self.input_embed_key.setText(self.embed_key)
        layout.addWidget(self.input_embed_key)

        layout.addStretch()
        sub = QLabel("Key 加密存储在本地 config/api_key.json")
        sub.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(sub)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        btn_save = QPushButton("保存")
        btn_save.clicked.connect(self._do_save)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

    def _do_save(self):
        self.llm_key = self.input_llm_key.text().strip()
        self.embed_key = self.input_embed_key.text().strip()
        self.accept()


class ChatBubble(QFrame):
    def __init__(self, role: str, content: str, tool_info: str = "", parent=None):
        super().__init__(parent)
        s = get_scale()
        self.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(int(12*s), int(8*s), int(12*s), int(8*s))
        layout.setSpacing(int(4*s))
        role_label = QLabel("🤖 AI" if role == "assistant" else "👤 用户")
        role_label.setStyleSheet(f"font-weight: bold; font-size: {int(11*s)}px; color: #1a73e8;" if role == "assistant" else f"font-weight: bold; font-size: {int(11*s)}px; color: #2c3e50;")
        layout.addWidget(role_label)
        time_label = QLabel(datetime.now().strftime("%H:%M:%S"))
        time_label.setStyleSheet(f"font-size: {int(10*s)}px; color: #bdc3c7;")
        layout.addWidget(time_label)
        content_label = QLabel(content)
        content_label.setWordWrap(True)
        content_label.setTextFormat(Qt.RichText)
        content_label.setStyleSheet(f"font-size: {int(13*s)}px; line-height: 1.5;")
        layout.addWidget(content_label)
        if tool_info:
            tool_label = QLabel(tool_info)
            tool_label.setWordWrap(True)
            tool_label.setStyleSheet(f"font-size: {int(11*s)}px; color: #7f8c8d; background: #f0f0f0; border-radius: {int(4*s)}px; padding: {int(4*s)}px {int(8*s)}px;")
            layout.addWidget(tool_label)
        if role == "assistant":
            self.setStyleSheet("ChatBubble { background: #e8f0fe; border-radius: 8px; margin: 4px 40px 4px 8px; }")
        else:
            self.setStyleSheet("ChatBubble { background: #f5f6fa; border-radius: 8px; margin: 4px 8px 4px 40px; }")


class AgentWorker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, orchestrator: AgentOrchestrator, message: str, agent_name: str, history: list):
        super().__init__()
        self.orchestrator = orchestrator
        self.message = message
        self.agent_name = agent_name
        self.history = history

    def run(self):
        result = self.orchestrator.chat(self.message, self.agent_name, self.history)
        self.finished.emit(result)


class ReindexWorker(QThread):
    """后台重建 RAG 索引，不阻塞 UI"""
    finished = pyqtSignal(dict)

    def __init__(self, rag_service):
        super().__init__()
        self.rag_service = rag_service

    def run(self):
        try:
            stats = self.rag_service.rebuild_index()
            self.finished.emit(stats)
        except Exception as e:
            self.finished.emit({"total_chunks": 0, "files_processed": 0, "errors": [str(e)]})


class AIAnalysisTab(QWidget):
    """多 Agent AI 分析面板 — 总管 + 三个专家"""

    def __init__(self, db: DatabaseManager, rag_service=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.rag_service = rag_service
        self.orchestrator = AgentOrchestrator(db, rag_service=rag_service)
        self.chat_history = []
        self.current_agent = "quality_inspector"  # 默认总管
        self._worker = None
        self._load_api_key()
        self._init_ui()

    def _api_key_path(self) -> str:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        return os.path.join(project_root, "config", "api_key.json")

    def _load_api_key(self):
        try:
            with open(self._api_key_path(), "r") as f:
                data = json.load(f)
                key = data.get("deepseek_api_key", "")
                if key:
                    self.orchestrator.set_api_key(key)
                embed_key = data.get("embedding_api_key", "")
                if embed_key:
                    self.orchestrator.set_embed_key(embed_key)
        except Exception:
            pass

    def _save_api_keys(self, llm_key: str, embed_key: str):
        os.makedirs(os.path.dirname(self._api_key_path()), exist_ok=True)
        with open(self._api_key_path(), "w") as f:
            json.dump({
                "deepseek_api_key": llm_key,
                "embedding_api_key": embed_key,
            }, f)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # ── 顶部工具栏 ──
        toolbar = QHBoxLayout()
        title = QLabel("🤖 AI 质检分析")
        title.setStyleSheet(f"font-size: {int(16*get_scale())}px; font-weight: bold; color: #2c3e50;")
        toolbar.addWidget(title)
        toolbar.addSpacing(20)

        # Agent 选择器
        toolbar.addWidget(QLabel("Agent:"))
        self.combo_agent = QComboBox()
        self.combo_agent.setMinimumWidth(160)
        agents = self.orchestrator.get_agent_list()
        for a in agents:
            label = f"{'🏠' if a['role']=='manager' else '🔧'} {a['display']} ({a['tools']}工具)"
            self.combo_agent.addItem(label, a["name"])
        self.combo_agent.currentIndexChanged.connect(self._on_agent_changed)
        toolbar.addWidget(self.combo_agent)

        toolbar.addStretch()

        api_status = "已配置 ✅" if self.orchestrator.is_configured() else "未配置 ⚠️"
        self.btn_api_key = QPushButton(f"API Key: {api_status}")
        self.btn_api_key.clicked.connect(self._configure_api_key)
        toolbar.addWidget(self.btn_api_key)

        self.btn_clear = QPushButton("清空对话")
        self.btn_clear.clicked.connect(self._clear_chat)
        toolbar.addWidget(self.btn_clear)

        self.btn_reindex = QPushButton("📚 重建索引")
        self.btn_reindex.setToolTip("重新索引知识库和文档")
        self.btn_reindex.clicked.connect(self._rebuild_rag_index)
        toolbar.addWidget(self.btn_reindex)
        layout.addLayout(toolbar)

        # ── 快捷问题 ──
        shortcuts = QHBoxLayout()
        for text, msg in [
            ("📊 今日统计", "今天检测了多少件？各产线合格率多少？"),
            ("🪡 双针分析", "帮我看看双针最近的质量趋势"),
            ("📍 单针分析", "单针 d=7.2mm 这个样本严重吗？"),
            ("⭕ 孔径分析", "孔径 12.5mm 椭圆度 0.8 什么情况？"),
            ("📋 查标准", "双针装饰线的质量标准是什么？"),
        ]:
            btn = QPushButton(text)
            s = get_scale()
            btn.setStyleSheet(f"QPushButton {{ background: #f0f0f0; border-radius: {int(12*s)}px; padding: {int(4*s)}px {int(14*s)}px; font-size: {int(12*s)}px; }} QPushButton:hover {{ background: #e8f0fe; color: #1a73e8; }}")
            btn.clicked.connect(lambda checked, m=msg: self._send_message(m))
            shortcuts.addWidget(btn)
        shortcuts.addStretch()
        layout.addLayout(shortcuts)

        # ── 聊天区域 ──
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.NoFrame)
        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(4)
        self.chat_layout.addStretch()
        self.chat_scroll.setWidget(self.chat_container)
        layout.addWidget(self.chat_scroll, 1)

        # ── 输入 ──
        input_layout = QHBoxLayout()
        self.input_box = QTextEdit()
        self.input_box.setPlaceholderText("输入问题... 如: 今天各产线质量怎么样？")
        self.input_box.setMaximumHeight(80)
        self.input_box.setMinimumHeight(40)
        input_layout.addWidget(self.input_box)
        self.btn_send = QPushButton("发送")
        self.btn_send.setMinimumHeight(40)
        self.btn_send.setMinimumWidth(80)
        self.btn_send.clicked.connect(self._on_send_clicked)
        self.btn_send.setEnabled(self.orchestrator.is_configured())
        input_layout.addWidget(self.btn_send)
        layout.addLayout(input_layout)

        self.label_status = QLabel("选择 Agent 后输入问题" if self.orchestrator.is_configured() else "请先配置 API Key")
        self.label_status.setStyleSheet(f"font-size: {int(11*get_scale())}px; color: #7f8c8d;")
        layout.addWidget(self.label_status)

        self._show_welcome()

    def _show_welcome(self):
        if self.orchestrator.is_configured():
            cfg = self.orchestrator.agent_configs.get("quality_inspector", {})
            agents = self.orchestrator.get_agent_list()
            names = "\n".join(f"  • {a['display']} — {a['tools']} 个专用工具" for a in agents)
            self._add_bubble("assistant",
                f"你好！我是<b>{cfg.get('display_name', '质检总管')}</b>\n\n"
                f"可用 Agent:\n{names}\n\n"
                f"默认由总管应答，专业问题自动路由。\n"
                f"也可以用上方下拉框直接找某个专家。"
            )

    def _add_bubble(self, role: str, content: str, tool_info: str = ""):
        bubble = ChatBubble(role, content, tool_info)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        QTimer.singleShot(100, lambda: self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()))

    def _on_agent_changed(self):
        self.current_agent = self.combo_agent.currentData()
        self.chat_history = []
        self.label_status.setText(f"已切换到 {self.current_agent}")

    def _on_send_clicked(self):
        msg = self.input_box.toPlainText().strip()
        if msg:
            self._send_message(msg)
        self.input_box.clear()

    def _send_message(self, text: str):
        if not text:
            return
        if not self.orchestrator.is_configured():
            QMessageBox.warning(self, "提示", "请先配置 API Key")
            return
        self._add_bubble("user", text.replace("\n", "<br>"))
        self.chat_history.append({"role": "user", "content": text})
        self.input_box.setEnabled(False)
        self.btn_send.setEnabled(False)
        self.label_status.setText("🤔 分析中...")
        self._worker = AgentWorker(self.orchestrator, text, self.current_agent, self.chat_history)
        self._worker.finished.connect(self._on_reply)
        self._worker.start()

    def _on_reply(self, result: dict):
        self.input_box.setEnabled(True)
        self.btn_send.setEnabled(True)
        if result["error"]:
            self._add_bubble("assistant", f"❌ {result['error']}")
            self.label_status.setText("出错，请重试")
            return
        tool_info = ""
        if result["tool_calls"]:
            parts = []
            for tc in result["tool_calls"]:
                parts.append(f"🔧 {tc['tool']} → {json.dumps(tc.get('result', {}), ensure_ascii=False)[:120]}")
            tool_info = "\n".join(parts)
        reply_html = self._md_to_html(result["reply"])
        self._add_bubble("assistant", reply_html, tool_info)
        self.chat_history.append({"role": "assistant", "content": result["reply"]})
        self.label_status.setText("就绪")

    def _md_to_html(self, text: str) -> str:
        import re
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        if '|' in text and '\n|' in text:
            lines = text.split('\n')
            in_table = False
            out = []
            for line in lines:
                if line.startswith('|') and '|' in line[1:]:
                    if not in_table:
                        out.append(f'<pre style="font-size:{int(11*get_scale())}px; background:#f9fafb; padding:{int(8*get_scale())}px; border-radius:{int(4*get_scale())}px;">')
                        in_table = True
                    out.append(line)
                else:
                    if in_table:
                        out.append('</pre>')
                        in_table = False
                    out.append(line)
            if in_table:
                out.append('</pre>')
            text = '\n'.join(out)
        text = text.replace('\n', '<br>')
        return text

    def _configure_api_key(self):
        llm_current = self.orchestrator.api_key
        embed_current = getattr(self.orchestrator, 'embed_key', '')
        dlg = ApiKeyDialog(self, llm_current, embed_current)
        if dlg.exec_():
            llm_key = dlg.llm_key
            embed_key = dlg.embed_key
            # 更新 LLM Key
            if llm_key:
                self._save_api_keys(llm_key, embed_key)
                self.orchestrator.set_api_key(llm_key)
                self.btn_send.setEnabled(True)
                self.label_status.setText("已就绪")
            else:
                self._save_api_keys("", embed_key)
                self.orchestrator.set_api_key("")
                self.btn_send.setEnabled(False)
            # 更新 Embedding Key
            if hasattr(self.orchestrator, 'set_embed_key'):
                self.orchestrator.set_embed_key(embed_key)
            # 按钮文字
            parts = []
            parts.append("LLM ✅" if llm_key else "LLM ⚠️")
            if embed_key:
                parts.append("向量 ✅")
            self.btn_api_key.setText(f"API Key: {' | '.join(parts)}")

    def _clear_chat(self):
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.chat_history = []
        self._show_welcome()

    def _rebuild_rag_index(self):
        """重建 RAG 知识库索引（后台线程，不阻塞 UI）"""
        if not self.rag_service:
            QMessageBox.warning(self, "提示", "RAG 服务未初始化")
            return
        if not self.rag_service.is_ready():
            QMessageBox.warning(self, "提示", "请先配置 Embedding API Key")
            return

        self.btn_reindex.setEnabled(False)
        self.label_status.setText("📚 重建索引中...")
        self._reindex_worker = ReindexWorker(self.rag_service)
        self._reindex_worker.finished.connect(self._on_reindex_done)
        self._reindex_worker.start()

    def _on_reindex_done(self, stats: dict):
        """重建索引完成回调"""
        self.btn_reindex.setEnabled(True)
        if stats.get("errors"):
            err_msg = "; ".join(stats["errors"])
            self.label_status.setText(
                f"索引完成（有警告）: {stats['total_chunks']} 块, {stats['files_processed']} 文件"
            )
            QMessageBox.information(self, "重建完成",
                f"索引 {stats['total_chunks']} 个文本块 ({stats['files_processed']} 个文件)\n\n"
                f"警告: {err_msg}")
        elif stats.get("total_chunks", 0) > 0:
            self.label_status.setText(
                f"索引完成: {stats['total_chunks']} 块, {stats['files_processed']} 文件"
            )
        else:
            self.label_status.setText("索引重建失败")
            QMessageBox.critical(self, "重建失败",
                stats.get("errors", ["未知错误"])[0] if stats.get("errors") else "未知错误")

    def refresh(self):
        self._load_api_key()
        has_llm = self.orchestrator.is_configured()
        has_embed = bool(getattr(self.orchestrator, 'embed_key', ''))
        has_rag = self.rag_service is not None and self.rag_service.is_ready()
        if has_llm and has_embed and has_rag:
            self.btn_api_key.setText("API Key: LLM ✅ | 向量 ✅ | RAG ✅")
        elif has_llm and has_embed:
            self.btn_api_key.setText("API Key: LLM ✅ | 向量 ✅ | RAG ⚠️")
        elif has_llm:
            self.btn_api_key.setText("API Key: LLM ✅ | 向量 ⚠️")
        else:
            self.btn_api_key.setText("API Key: 未配置 ⚠️")
        self.btn_send.setEnabled(has_llm)
        self.btn_reindex.setEnabled(has_rag)
