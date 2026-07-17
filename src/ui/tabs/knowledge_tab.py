"""知识库管理 Tab — 统一管理 JSON 标准 / Excel BOM / CSV 文档"""

import os, json, sys, shutil, logging, traceback

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QDoubleSpinBox,
    QFormLayout, QGroupBox, QFileDialog, QMessageBox, QSplitter,
    QComboBox, QTextEdit, QTableWidget, QTableWidgetItem,
    QStackedWidget, QHeaderView, QAbstractItemView, QFrame,
)
from PyQt5.QtCore import Qt

from ui_system.effects import apply_soft_shadow
from ui_system.page_header import PageHeader
from ui_system.responsive import ResponsiveMetrics
from ui_system.responsive_layout import apply_panel_layout, apply_workspace_layout
from ui_system.tokens import SPACING
from ui_system.widgets.buttons import DangerButton, GhostButton, PrimaryButton, SecondaryButton
from ui_system.widgets.empty_state import EmptyState

log = logging.getLogger("knowledge_tab")

# ── 调试日志：写入项目根目录 ──
def _debug_log(msg: str):
    log.debug(msg)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
KNOWLEDGE_DIR = os.path.join(PROJECT_ROOT, "knowledge")

TASK_TYPES = ["双针装饰线", "单针偏移", "孔径分析"]

FILE_ICONS = {".json": "JSON", ".xlsx": "XLSX", ".xls": "XLS", ".csv": "CSV"}


class KnowledgeTab(QWidget):
    """知识库管理页：左侧文件列表，右侧按类型显示编辑/预览"""

    def __init__(self, rag_service=None, parent=None):
        super().__init__(parent)
        self.rag_service = rag_service
        self._current_file = None       # 文件名（含扩展名）
        self._current_data = None       # JSON 数据（仅 JSON 文件）
        self._init_ui()
        self.refresh()

    # ═══════════════════════════════════════════════════════════
    # UI 构建
    # ═══════════════════════════════════════════════════════════

    def _init_ui(self):
        layout = QVBoxLayout(self)
        self.root_layout = layout
        layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        layout.setSpacing(SPACING.md)
        layout.addWidget(
            PageHeader("知识库", "管理质量标准、BOM 与可检索的现场文档")
        )

        self.content_splitter = QSplitter(Qt.Horizontal)
        self.content_splitter.setChildrenCollapsible(False)

        left = QFrame()
        self.sources_panel = left
        left.setObjectName("KnowledgeSourcesPanel")
        left.setProperty("panel", True)
        left_layout = QVBoxLayout(left)
        self.sources_layout = left_layout
        left_layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        left_layout.setSpacing(SPACING.sm)

        left_layout.addWidget(QLabel("知识来源"))
        self.file_list = QListWidget()
        self.file_list.setAccessibleName("知识来源")
        self.source_list = self.file_list
        self.file_list.currentRowChanged.connect(self._on_file_selected)
        left_layout.addWidget(self.file_list, 1)

        btn_row = QHBoxLayout()
        self.source_actions_layout = btn_row
        btn_row.setSpacing(SPACING.xs)
        self.btn_new = SecondaryButton("新增标准")
        self.btn_new.setToolTip("新建车型质检标准 JSON")
        self.btn_new.clicked.connect(self._new_json)
        btn_row.addWidget(self.btn_new)

        self.btn_import = PrimaryButton("导入文档")
        self.btn_import.setToolTip("导入 JSON / Excel / CSV 到知识库")
        self.btn_import.clicked.connect(self._import_file)
        btn_row.addWidget(self.btn_import)

        self.btn_delete = DangerButton("删除")
        self.btn_delete.setToolTip("从知识库中移除此文件")
        self.btn_delete.clicked.connect(self._delete_current)
        btn_row.addWidget(self.btn_delete)
        left_layout.addLayout(btn_row)

        # 存储路径显示
        path_row = QHBoxLayout()
        path_label = QLabel("知识库目录：knowledge")
        path_label.setToolTip(KNOWLEDGE_DIR)
        path_label.setProperty("muted", True)
        path_label.setWordWrap(True)
        path_row.addWidget(path_label, 1)
        btn_open = GhostButton("打开")
        btn_open.setToolTip("在资源管理器中打开知识库目录")
        btn_open.clicked.connect(lambda: os.startfile(KNOWLEDGE_DIR))
        path_row.addWidget(btn_open)
        left_layout.addLayout(path_row)

        self.content_splitter.addWidget(left)

        self.detail_panel = QFrame()
        self.detail_panel.setObjectName("KnowledgeDetailPanel")
        self.detail_panel.setProperty("panel", True)
        right_layout = QVBoxLayout(self.detail_panel)
        self.detail_layout = right_layout
        right_layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.lg)

        self.stack = QStackedWidget()

        # 页面 0: JSON 标准编辑器
        self.page_json = self._build_json_editor()
        self.stack.addWidget(self.page_json)

        # 页面 1: 表格预览（Excel/CSV）
        self.page_table = self._build_table_preview()
        self.stack.addWidget(self.page_table)

        # 页面 2: 空占位
        self.page_empty = EmptyState(
            "选择知识来源",
            "从左侧选择文件后，这里将显示标准参数或表格预览",
            "",
        )
        self.stack.addWidget(self.page_empty)

        self.stack.setCurrentIndex(2)

        right_layout.addWidget(self.stack)
        self.content_splitter.addWidget(self.detail_panel)
        self.content_splitter.setStretchFactor(0, 30)
        self.content_splitter.setStretchFactor(1, 70)
        self.content_splitter.setSizes([300, 700])
        layout.addWidget(self.content_splitter, 1)
        apply_soft_shadow(left, blur_radius=22, y_offset=5, alpha=18)
        apply_soft_shadow(self.detail_panel, blur_radius=22, y_offset=5, alpha=18)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not hasattr(self, "content_splitter"):
            return
        total = max(1, self.content_splitter.width() - self.content_splitter.handleWidth())
        source_width = round(total * 0.30)
        self.content_splitter.setSizes([source_width, total - source_width])

    def _build_json_editor(self) -> QWidget:
        """JSON 标准编辑面板"""
        page = QWidget()
        layout = QVBoxLayout(page)
        self.json_editor_layout = layout

        # 基本信息
        info_group = QGroupBox("基本信息")
        info_form = QFormLayout(info_group)
        self.input_vehicle_name = QLineEdit()
        self.input_vehicle_name.setPlaceholderText("如 F520M, X5M")
        info_form.addRow("车型名称", self.input_vehicle_name)
        self.input_description = QLineEdit()
        self.input_description.setPlaceholderText("如 F520M 座椅面套")
        info_form.addRow("描述", self.input_description)
        layout.addWidget(info_group)

        # 任务类型
        self.combo_task = QComboBox()
        self.combo_task.addItems(TASK_TYPES)
        self.combo_task.currentTextChanged.connect(self._on_task_changed)
        layout.addWidget(self.combo_task)

        # 标准参数
        std_group = QGroupBox("标准参数")
        std_form = QFormLayout(std_group)

        def _spin(v=4.0, mx=999):
            s = QDoubleSpinBox()
            s.setRange(0.1, mx); s.setDecimals(2); s.setSuffix(" mm")
            s.setValue(v)
            return s

        self.spin_value = _spin(4.0)
        std_form.addRow("标准值", self.spin_value)
        self.spin_tolerance = _spin(1.0, 99)
        std_form.addRow("公差 (±)", self.spin_tolerance)
        self.spin_mild = _spin(1.0)
        std_form.addRow("轻微阈值", self.spin_mild)
        self.spin_moderate = _spin(1.5)
        std_form.addRow("中度阈值", self.spin_moderate)
        self.spin_severe = _spin(3.0)
        std_form.addRow("严重阈值", self.spin_severe)
        self.spin_redline = _spin(1.0)
        std_form.addRow("安全红线", self.spin_redline)

        layout.addWidget(std_group)

        self.save_button = PrimaryButton("保存标准")
        self.save_button.clicked.connect(self._save_json)
        layout.addWidget(self.save_button)
        layout.addStretch()
        return page

    def _build_table_preview(self) -> QWidget:
        """Excel/CSV 表格预览面板"""
        page = QWidget()
        layout = QVBoxLayout(page)
        self.table_preview_layout = layout

        self.table_info = QLabel()
        self.table_info.setStyleSheet("font-weight: bold; font-size: 13px; margin-bottom: 4px;")
        layout.addWidget(self.table_info)

        self.sheet_combo = QComboBox()
        self.sheet_combo.currentIndexChanged.connect(self._on_sheet_changed)
        layout.addWidget(self.sheet_combo)

        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        return page

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        apply_workspace_layout(self.root_layout, metrics)
        apply_panel_layout(self.sources_layout, metrics, dense=True)
        apply_panel_layout(self.detail_layout, metrics, dense=False)
        self.source_actions_layout.setSpacing(max(6, metrics.content_gap - 6))
        for layout in (self.json_editor_layout, self.table_preview_layout):
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(metrics.content_gap)
        self.sources_panel.setMinimumWidth(280 if metrics.body_font >= 15 else 250)

    # ═══════════════════════════════════════════════════════════
    # 列表刷新
    # ═══════════════════════════════════════════════════════════

    def refresh(self):
        """刷新文件列表"""
        os.makedirs(KNOWLEDGE_DIR, exist_ok=True)
        self.file_list.blockSignals(True)
        self.file_list.clear()

        for fname in sorted(os.listdir(KNOWLEDGE_DIR)):
            ext = os.path.splitext(fname)[1].lower()
            if ext in FILE_ICONS:
                icon = FILE_ICONS.get(ext, "FILE")
                item = QListWidgetItem(f"{icon}  {fname}")
                item.setData(Qt.UserRole, fname)
                self.file_list.addItem(item)

        self.file_list.blockSignals(False)
        if self.file_list.count() > 0:
            self.file_list.setCurrentRow(0)

    # ═══════════════════════════════════════════════════════════
    # 文件选择
    # ═══════════════════════════════════════════════════════════

    def _on_file_selected(self, row: int):
        _debug_log(f"_on_file_selected row={row}")
        if row < 0:
            self.stack.setCurrentIndex(2)
            return

        item = self.file_list.item(row)
        if item is None:
            _debug_log("  item is None, return")
            return
        fname = item.data(Qt.UserRole)
        _debug_log(f"  fname={fname}")
        if not fname:
            return

        self._current_file = fname
        fpath = os.path.join(KNOWLEDGE_DIR, fname)
        ext = os.path.splitext(fname)[1].lower()
        _debug_log(f"  fpath={fpath}, ext={ext}, exists={os.path.exists(fpath)}")

        try:
            if ext == ".json":
                _debug_log("  -> _load_json_file")
                self._load_json_file(fpath)
            elif ext in (".xlsx", ".xls"):
                _debug_log("  -> _load_excel_file")
                self._load_excel_file(fpath)
            elif ext == ".csv":
                _debug_log("  -> _load_csv_file")
                self._load_csv_file(fpath)
            else:
                self.stack.setCurrentIndex(2)
            _debug_log(f"  SUCCESS")
        except Exception as e:
            _debug_log(f"  EXCEPTION: {type(e).__name__}: {e}\n{traceback.format_exc()}")
            log.error(f"加载文件失败 [{fname}]: {e}")
            QMessageBox.warning(self, "加载失败", f"无法加载 {fname}:\n{e}")
            self.stack.setCurrentIndex(2)

    def _load_json_file(self, fpath: str):
        """加载 JSON 标准文件 → 编辑器"""
        _debug_log(f"    _load_json_file: {fpath}")
        # 清理 Excel/CSV 旧状态
        self._excel_wb = None
        self._csv_rows = None

        vname = os.path.splitext(os.path.basename(fpath))[0]
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                self._current_data = json.load(f)
        except Exception:
            self._current_data = {"vehicle": vname, "description": "", "standards": {}}

        self.input_vehicle_name.setText(self._current_data.get("vehicle", vname))
        self.input_description.setText(self._current_data.get("description", ""))
        self.combo_task.setCurrentIndex(0)
        self._on_task_changed(TASK_TYPES[0])
        self.stack.setCurrentIndex(0)

    def _load_excel_file(self, fpath: str):
        """加载 Excel 文件 → 表格预览"""
        _debug_log(f"    _load_excel_file: {fpath}")
        import openpyxl

        self._loading = True
        try:
            # 清理 CSV 旧状态
            self._csv_rows = None
            self._excel_wb = openpyxl.load_workbook(fpath, data_only=True)
            _debug_log(f"    sheets={self._excel_wb.sheetnames}")

            self.sheet_combo.clear()
            self.sheet_combo.addItems(self._excel_wb.sheetnames)

            self.table_info.setText(
                f"{os.path.basename(fpath)}  —  {len(self._excel_wb.sheetnames)} 个工作表"
            )
            self.stack.setCurrentIndex(1)

            if self._excel_wb.sheetnames:
                self._show_sheet(0)
        finally:
            self._loading = False

    def _load_csv_file(self, fpath: str):
        """加载 CSV 文件 → 表格预览"""
        import csv

        self._loading = True
        try:
            # 清理 Excel 旧状态
            self._excel_wb = None
            self._csv_rows = []
            with open(fpath, "r", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                self._csv_rows = list(reader)

            self.sheet_combo.clear()
            self.sheet_combo.addItem("Sheet 1")

            self.table_info.setText(
                f"{os.path.basename(fpath)}  —  {len(self._csv_rows)} 行"
            )
            self.stack.setCurrentIndex(1)
            self._show_csv()
        finally:
            self._loading = False

    def _on_sheet_changed(self, idx: int):
        if idx < 0 or getattr(self, '_loading', False):
            return
        if getattr(self, '_excel_wb', None):
            self._show_sheet(idx)
        elif getattr(self, '_csv_rows', None):
            self._show_csv()

    def _show_sheet(self, idx: int):
        """显示 Excel 工作表内容"""
        wb = getattr(self, '_excel_wb', None)
        if not wb:
            _debug_log(f"    _show_sheet({idx}): no workbook")
            return
        if idx < 0 or idx >= len(wb.worksheets):
            _debug_log(f"    _show_sheet({idx}): out of range (0..{len(wb.worksheets)-1})")
            return
        ws = wb.worksheets[idx]
        _debug_log(f"    _show_sheet({idx}): {ws.max_row}r x {ws.max_column}c")

        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.table.setRowCount(ws.max_row)
        self.table.setColumnCount(ws.max_column)

        headers = []
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=1, column=c).value
            headers.append(str(v) if v is not None else f"列{c}")
        self.table.setHorizontalHeaderLabels(headers)

        for r in range(ws.max_row):
            for c in range(ws.max_column):
                v = ws.cell(row=r + 1, column=c + 1).value
                self.table.setItem(r, c, QTableWidgetItem(str(v) if v is not None else ""))

        self.table.resizeColumnsToContents()

    def _show_csv(self):
        """显示 CSV 内容"""
        rows = getattr(self, '_csv_rows', None)
        if not rows:
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            return

        ncols = max(len(r) for r in rows) if rows else 0
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.table.setRowCount(len(rows))
        self.table.setColumnCount(ncols)

        if rows:
            headers = list(rows[0]) if rows else []
            while len(headers) < ncols:
                headers.append(f"列{len(headers)+1}")
            self.table.setHorizontalHeaderLabels(headers)

            for r in range(len(rows)):
                for c in range(min(len(rows[r]), ncols)):
                    self.table.setItem(r, c, QTableWidgetItem(str(rows[r][c])))

        self.table.resizeColumnsToContents()

    # ═══════════════════════════════════════════════════════════
    # JSON 任务类型切换
    # ═══════════════════════════════════════════════════════════

    def _on_task_changed(self, task_name: str):
        if not self._current_data:
            return
        std = self._current_data.get("standards", {}).get(task_name, {})
        self.spin_value.setValue(std.get("standard_value", 4.0))
        self.spin_tolerance.setValue(std.get("tolerance", 1.0))
        self.spin_mild.setValue(std.get("severity_mild", 1.0))
        self.spin_moderate.setValue(std.get("severity_moderate", 1.5))
        self.spin_severe.setValue(std.get("severity_severe", 3.0))
        self.spin_redline.setValue(std.get("redline", 1.0))

    # ═══════════════════════════════════════════════════════════
    # 保存 JSON
    # ═══════════════════════════════════════════════════════════

    def _save_json(self):
        if not self._current_data:
            return
        task = self.combo_task.currentText()
        if "standards" not in self._current_data:
            self._current_data["standards"] = {}

        self._current_data["vehicle"] = self.input_vehicle_name.text().strip()
        self._current_data["description"] = self.input_description.text().strip()
        self._current_data["standards"][task] = {
            "standard_value": round(self.spin_value.value(), 2),
            "tolerance": round(self.spin_tolerance.value(), 2),
            "unit": "mm",
            "severity_mild": round(self.spin_mild.value(), 2),
            "severity_moderate": round(self.spin_moderate.value(), 2),
            "severity_severe": round(self.spin_severe.value(), 2),
            "redline": round(self.spin_redline.value(), 2),
        }

        new_vehicle = self._current_data["vehicle"]
        fpath = os.path.join(KNOWLEDGE_DIR, f"{new_vehicle}.json")

        # 改名：删旧文件
        old_vehicle = (os.path.splitext(self._current_file)[0]
                       if self._current_file and self._current_file.endswith(".json")
                       else None)
        if old_vehicle and old_vehicle != new_vehicle:
            old_path = os.path.join(KNOWLEDGE_DIR, f"{old_vehicle}.json")
            if os.path.exists(old_path):
                os.remove(old_path)

        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(self._current_data, f, ensure_ascii=False, indent=2)

        self._current_file = f"{new_vehicle}.json"
        self.refresh()
        self._select_file(self._current_file)

        # RAG
        self._reindex_knowledge(new_vehicle, self._current_data)
        QMessageBox.information(self, "保存成功", f"知识库 [{new_vehicle}] 已保存")

    # ═══════════════════════════════════════════════════════════
    # 新增 JSON
    # ═══════════════════════════════════════════════════════════

    def _new_json(self):
        vname = "新车型"
        base = vname
        i = 1
        while os.path.exists(os.path.join(KNOWLEDGE_DIR, f"{vname}.json")):
            vname = f"{base}_{i}"; i += 1
        data = {"vehicle": vname, "description": "", "standards": {}}
        fpath = os.path.join(KNOWLEDGE_DIR, f"{vname}.json")
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        self.refresh()
        self._select_file(f"{vname}.json")

    # ═══════════════════════════════════════════════════════════
    # 导入文档（JSON / Excel / CSV 直接复制到 knowledge/）
    # ═══════════════════════════════════════════════════════════

    def _import_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "导入知识库文档",
            "", "知识库文档 (*.json *.csv *.xlsx *.xls);;所有文件 (*.*)"
        )
        if not path:
            return

        fname = os.path.basename(path)
        ext = os.path.splitext(fname)[1].lower()

        if ext not in (".json", ".csv", ".xlsx", ".xls"):
            QMessageBox.warning(self, "不支持的格式", f"不支持 .{ext} 格式\n支持的格式: JSON / CSV / Excel")
            return

        try:
            dest = os.path.join(KNOWLEDGE_DIR, fname)
            if os.path.exists(dest):
                reply = QMessageBox.question(self, "文件已存在",
                    f"'{fname}' 已存在，是否覆盖？",
                    QMessageBox.Yes | QMessageBox.No)
                if reply != QMessageBox.Yes:
                    return

            # 直接复制原文件
            shutil.copy2(path, dest)

            self.refresh()
            self._select_file(fname)

            # RAG 重建索引
            self._rag_rebuild()
            QMessageBox.information(self, "导入成功", f"已导入: {fname}")
        except Exception as e:
            QMessageBox.critical(self, "导入失败", str(e))

    # ═══════════════════════════════════════════════════════════
    # 删除文件
    # ═══════════════════════════════════════════════════════════

    def _delete_current(self):
        if not self._current_file:
            return
        fname = self._current_file
        vehicle = os.path.splitext(fname)[0]

        if vehicle == "通用":
            QMessageBox.warning(self, "无法删除", "通用标准不可删除")
            return

        reply = QMessageBox.question(
            self, "确认删除",
            f"确认从知识库中删除 [{fname}]？\n此操作不可恢复。",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        fpath = os.path.join(KNOWLEDGE_DIR, fname)
        if os.path.exists(fpath):
            os.remove(fpath)

        # RAG
        if self.rag_service:
            try:
                if fname.endswith(".json"):
                    self.rag_service.delete_vehicle(vehicle)
                else:
                    self.rag_service.delete_source(fname)
            except Exception as e:
                log.warning(f"RAG delete failed: {e}")

        self._current_file = None
        self._current_data = None
        self.refresh()
        self.stack.setCurrentIndex(2)

    # ═══════════════════════════════════════════════════════════
    # RAG 辅助
    # ═══════════════════════════════════════════════════════════

    def _reindex_knowledge(self, vehicle: str, data: dict):
        """JSON 保存后增量更新索引"""
        if not self.rag_service:
            return
        try:
            cnt = self.rag_service.index_json_knowledge(vehicle, data)
            log.info(f"RAG indexed {cnt} chunks for '{vehicle}'")
        except Exception as e:
            log.warning(f"RAG re-index failed: {e}")

    def _rag_rebuild(self):
        """导入新文档后全量重建索引（后台）"""
        if not self.rag_service or not self.rag_service.is_ready():
            return
        try:
            from PyQt5.QtCore import QThread, pyqtSignal

            class _R(QThread):
                done = pyqtSignal(dict)
                def __init__(self, rag):
                    super().__init__()
                    self.rag = rag
                def run(self):
                    s = self.rag.rebuild_index()
                    self.done.emit(s)

            self._rag_worker = _R(self.rag_service)
            self._rag_worker.done.connect(self._on_rag_done)
            self._rag_worker.start()
        except Exception as e:
            log.warning(f"RAG rebuild failed: {e}")

    def _on_rag_done(self, stats: dict):
        log.info(f"RAG rebuild done: {stats.get('total_chunks', 0)} chunks")

    def _select_file(self, fname: str):
        """在列表中选中指定文件"""
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item.data(Qt.UserRole) == fname:
                self.file_list.setCurrentRow(i)
                return
