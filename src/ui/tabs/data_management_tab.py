"""数据管理 Tab — 检测记录表格 + 筛选 + 编辑/删除/导出"""

import os
import json

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QDateEdit, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog, QMessageBox, QMenu, QAbstractItemView,
)
from PyQt5.QtCore import Qt, QDate, pyqtSignal

from services.record_service import RecordService
from services.audit_service import AuditService
from ui.edit_record_dialog import EditRecordDialog
from ui.styles import get_scale


class DataManagementTab(QWidget):
    """管理员数据管理页面"""

    data_changed = pyqtSignal()  # 数据变更时通知统计 Tab 刷新

    PAGE_SIZE = 25

    def __init__(
        self,
        record_service: RecordService,
        audit_service: AuditService,
        model_config: dict,
        current_user_id: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self.record_svc = record_service
        self.audit_svc = audit_service
        self.model_config = model_config
        self._current_user_id = current_user_id
        self.current_page = 0
        self.total_records = 0
        self._init_ui()
        self._load_filters()
        self._do_search()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # ── 筛选栏 ──
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(8)

        filter_layout.addWidget(QLabel("日期范围："))
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addMonths(-1))
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        filter_layout.addWidget(self.date_start)

        filter_layout.addWidget(QLabel("至"))
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        filter_layout.addWidget(self.date_end)

        filter_layout.addWidget(QLabel("车型："))
        self.combo_vehicle_filter = QComboBox()
        self.combo_vehicle_filter.addItem("全部", "")
        filter_layout.addWidget(self.combo_vehicle_filter)

        filter_layout.addWidget(QLabel("结果："))
        self.combo_result_filter = QComboBox()
        self.combo_result_filter.addItem("全部", -1)
        self.combo_result_filter.addItem("合格", 1)
        self.combo_result_filter.addItem("不合格", 0)
        filter_layout.addWidget(self.combo_result_filter)

        filter_layout.addWidget(QLabel("搜索："))
        self.input_search = QLineEdit()
        self.input_search.setPlaceholderText("图片/结果/备注")
        self.input_search.setMaximumWidth(150)
        self.input_search.returnPressed.connect(self._do_search)
        filter_layout.addWidget(self.input_search)

        btn_search = QPushButton("查询")
        btn_search.clicked.connect(self._do_search)
        filter_layout.addWidget(btn_search)

        btn_clear = QPushButton("清空")
        btn_clear.setStyleSheet(
            "QPushButton { background-color: #bdc3c7; color: #2c3e50; }"
            "QPushButton:hover { background-color: #95a5a6; }"
        )
        btn_clear.clicked.connect(self._clear_filters)
        filter_layout.addWidget(btn_clear)

        filter_layout.addStretch()

        self.btn_export = QPushButton("导出 CSV")
        self.btn_export.clicked.connect(self._export_csv)
        filter_layout.addWidget(self.btn_export)

        layout.addLayout(filter_layout)

        # ── 表格 ──
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "ID", "批次号", "车型", "加工内容", "工位", "检测结果",
            "置信度", "耗时(ms)", "操作员", "备注", "检测时间", "状态"
        ])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        # 让备注列拉伸填满剩余空间
        header.setSectionResizeMode(9, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.doubleClicked.connect(self._edit_record)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)

        # ── 底部翻页 ──
        bottom = QHBoxLayout()
        self.label_count = QLabel("共 0 条记录")
        self.label_count.setStyleSheet("color: #7f8c8d;")
        bottom.addWidget(self.label_count)
        bottom.addStretch()

        self.btn_prev = QPushButton("上一页")
        self.btn_prev.setStyleSheet(
            "QPushButton { background-color: #f0f0f0; color: #2c3e50; }"
            "QPushButton:hover { background-color: #e0e0e0; }"
        )
        self.btn_prev.clicked.connect(self._prev_page)
        bottom.addWidget(self.btn_prev)

        self.label_page = QLabel("第 1 页")
        self.label_page.setStyleSheet("color: #7f8c8d;")
        bottom.addWidget(self.label_page)

        self.btn_next = QPushButton("下一页")
        self.btn_next.setStyleSheet(
            "QPushButton { background-color: #f0f0f0; color: #2c3e50; }"
            "QPushButton:hover { background-color: #e0e0e0; }"
        )
        self.btn_next.clicked.connect(self._next_page)
        bottom.addWidget(self.btn_next)

        layout.addLayout(bottom)

    # ── 筛选 ──────────────────────────────────────────────

    def _load_filters(self):
        vehicles = self.record_svc.get_distinct_values("vehicle")
        for v in vehicles:
            self.combo_vehicle_filter.addItem(v, v)

    def _get_filter_params(self) -> dict:
        params = {}
        params["start_date"] = self.date_start.date().toString("yyyy-MM-dd")
        params["end_date"] = self.date_end.date().toString("yyyy-MM-dd")

        vehicle = self.combo_vehicle_filter.currentData()
        if vehicle:
            params["vehicle"] = vehicle

        result = self.combo_result_filter.currentData()
        if result is not None and result >= 0:
            params["class_id"] = result

        search = self.input_search.text().strip()
        if search:
            params["search_text"] = search

        return params

    def _do_search(self):
        self.current_page = 0
        self._refresh_table()

    def _clear_filters(self):
        self.date_start.setDate(QDate.currentDate().addMonths(-1))
        self.date_end.setDate(QDate.currentDate())
        self.combo_vehicle_filter.setCurrentIndex(0)
        self.combo_result_filter.setCurrentIndex(0)
        self.input_search.clear()
        self._do_search()

    # ── 表格刷新 ──────────────────────────────────────────

    def _refresh_table(self):
        filters = self._get_filter_params()
        self.total_records = self.record_svc.get_count(**filters)

        filters["limit"] = self.PAGE_SIZE
        filters["offset"] = self.current_page * self.PAGE_SIZE
        records = self.record_svc.query(**filters)

        self.table.setRowCount(len(records))
        for i, r in enumerate(records):
            self._set_row(i, r)

        # 自适应列宽（字体缩放后也能正确撑开）
        self.table.resizeColumnsToContents()
        # 备注列（index 9）拉伸填满剩余空间
        self.table.horizontalHeader().setSectionResizeMode(9, QHeaderView.Stretch)

        # 翻页
        total_pages = max(1, (self.total_records + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self.label_count.setText(f"共 {self.total_records} 条记录")
        self.label_page.setText(f"第 {self.current_page + 1}/{total_pages} 页")
        self.btn_prev.setEnabled(self.current_page > 0)
        self.btn_next.setEnabled(
            (self.current_page + 1) * self.PAGE_SIZE < self.total_records
        )

    def _set_row(self, row: int, record: dict):
        items = [
            str(record["id"]),
            record["batch_number"],
            record["vehicle"],
            record["content"],
            record.get("workstation", ""),
            record["label_text"],
            f"{record['confidence'] * 100:.1f}%",
            str(record["inference_time_ms"]),
            record.get("operator_display") or record.get("operator_name", ""),
            record.get("remark", ""),
            record["created_at"],
            "已删除" if record.get("is_deleted") else "正常",
        ]
        for col, text in enumerate(items):
            item = QTableWidgetItem(text)
            item.setData(Qt.UserRole, record["id"])
            item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            if record.get("is_deleted"):
                item.setForeground(Qt.gray)
            # 不合格标红（检测结果列 index=5）
            if col == 5 and record["class_id"] == 0:
                item.setForeground(Qt.red)
            elif col == 5 and record["class_id"] == 1:
                item.setForeground(Qt.darkGreen)
            self.table.setItem(row, col, item)

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._refresh_table()

    def _next_page(self):
        if (self.current_page + 1) * self.PAGE_SIZE < self.total_records:
            self.current_page += 1
            self._refresh_table()

    # ── 右键菜单 ──────────────────────────────────────────

    def _context_menu(self, pos):
        row = self.table.currentRow()
        if row < 0:
            return

        item = self.table.item(row, 0)
        if not item:
            return
        record_id = item.data(Qt.UserRole)
        record = self.record_svc.get_by_id(record_id)
        if not record:
            return

        menu = QMenu(self)
        menu.addAction("编辑", lambda: self._edit_record_by_id(record_id))

        if record.get("is_deleted"):
            menu.addAction("恢复", lambda: self._restore_record(record_id))
        else:
            menu.addAction("删除", lambda: self._delete_record(record_id))

        menu.exec_(self.table.viewport().mapToGlobal(pos))

    # ── 编辑 ──────────────────────────────────────────────

    def _edit_record(self, index):
        row = index.row()
        item = self.table.item(row, 0)
        if item:
            self._edit_record_by_id(item.data(Qt.UserRole))

    def _edit_record_by_id(self, record_id: int):
        record = self.record_svc.get_by_id(record_id)
        if not record:
            QMessageBox.warning(self, "错误", "记录不存在")
            return
        if record.get("is_deleted"):
            QMessageBox.warning(self, "提示", "该记录已删除，请先恢复")
            return

        dlg = EditRecordDialog(record, self.model_config, self)
        if dlg.exec_():
            data = dlg.get_modified_data()
            old_vals, new_vals = self.record_svc.get_old_new_diff(record_id, data)
            err = self.record_svc.update_record(record_id, data, self._current_user_id)
            if err:
                QMessageBox.critical(self, "错误", err)
                return

            self.audit_svc.log(
                self._current_user_id,
                "edit_record",
                "detection_records",
                record_id,
                {"old": old_vals, "new": new_vals},
            )
            self.data_changed.emit()
            self._refresh_table()

    # ── 删除/恢复 ─────────────────────────────────────────

    def _delete_record(self, record_id: int):
        reply = QMessageBox.question(
            self, "确认删除",
            f"确认删除记录 #{record_id}？\n此操作为软删除，可在审计日志中查看。",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        err = self.record_svc.soft_delete(record_id)
        if err:
            QMessageBox.warning(self, "错误", err)
            return

        self.audit_svc.log(self._current_user_id, "delete_record", "detection_records", record_id)
        self.data_changed.emit()
        self._refresh_table()

    def _restore_record(self, record_id: int):
        err = self.record_svc.restore(record_id)
        if err:
            QMessageBox.warning(self, "错误", err)
            return

        self.audit_svc.log(self._current_user_id, "restore_record", "detection_records", record_id)
        self.data_changed.emit()
        self._refresh_table()

    # ── 导出 ──────────────────────────────────────────────

    def _export_csv(self):
        default_name = f"detection_records_{QDate.currentDate().toString('yyyy-MM-dd')}.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出 CSV", default_name,
            "CSV 文件 (*.csv);;所有文件 (*.*)"
        )
        if not path:
            return

        filters = self._get_filter_params()
        err = self.record_svc.export_to_csv(path, **filters)
        if err:
            QMessageBox.warning(self, "导出失败", err)
        else:
            QMessageBox.information(self, "导出成功", f"已导出到：\n{path}")

    # ── 公开方法 ──────────────────────────────────────────

    def refresh(self):
        self._load_filters()
        self._do_search()

    def set_user_id(self, user_id: int):
        """设置当前操作用户 ID（供审计日志用）"""
        self._current_user_id = user_id
