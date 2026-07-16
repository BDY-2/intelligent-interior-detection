"""统计分析 Tab — KPI 卡片 + 趋势图 + 维度分析"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QDateEdit, QPushButton, QFrame, QScrollArea,
)
from PyQt5.QtCore import Qt, QDate

from services.stats_service import StatsService
from ui.charts.bar_chart import BarChart
from ui.charts.line_chart import LineChart
from ui.charts.pie_chart import PieChart
from ui.styles import get_scale


class StatisticsTab(QWidget):
    """管理员统计分析页面"""

    def __init__(self, stats_service: StatsService, parent=None):
        super().__init__(parent)
        self.stats = stats_service
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # 日期范围
        date_layout = QHBoxLayout()
        date_layout.addWidget(QLabel("统计范围："))
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addMonths(-1))
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        date_layout.addWidget(self.date_start)

        date_layout.addWidget(QLabel("至"))
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        date_layout.addWidget(self.date_end)

        self.btn_refresh = QPushButton("刷新")
        self.btn_refresh.clicked.connect(self._refresh)
        date_layout.addWidget(self.btn_refresh)

        date_layout.addStretch()
        layout.addLayout(date_layout)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(12)

        # KPI 卡片行
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(16)

        self.card_total = self._make_kpi_card("检测总数", "0", "#1a73e8")
        self.card_pass = self._make_kpi_card("合格数", "0", "#2ecc71")
        self.card_fail = self._make_kpi_card("不合格数", "0", "#e74c3c")
        self.card_rate = self._make_kpi_card("合格率", "0%", "#f39c12")

        kpi_layout.addWidget(self.card_total)
        kpi_layout.addWidget(self.card_pass)
        kpi_layout.addWidget(self.card_fail)
        kpi_layout.addWidget(self.card_rate)
        scroll_layout.addLayout(kpi_layout)

        # 每日趋势
        self.line_chart = LineChart()
        scroll_layout.addWidget(self.line_chart)

        # 车型 + 结果分布
        charts_row = QHBoxLayout()
        self.bar_vehicle = BarChart()
        self.pie_result = PieChart()
        charts_row.addWidget(self.bar_vehicle)
        charts_row.addWidget(self.pie_result)
        scroll_layout.addLayout(charts_row)

        # 操作员统计
        self.bar_operator = BarChart()
        scroll_layout.addWidget(self.bar_operator)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

    def _make_kpi_card(self, label: str, value: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("kpiCard")
        card.setStyleSheet(
            f"""#kpiCard {{
                background-color: #ffffff;
                border: 1px solid #dcdde1;
                border-left: 4px solid {accent_color};
                border-radius: 8px;
                padding: 14px;
            }}"""
        )
        card.setMinimumSize(200, 100)
        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(12, 8, 12, 8)
        vbox.setSpacing(4)

        value_label = QLabel(value)
        value_label.setObjectName("kpiValue")
        s = get_scale()
        value_label.setStyleSheet(
            f"font-size: {int(28*s)}px; font-weight: bold; color: {accent_color};"
        )
        vbox.addWidget(value_label)

        text_label = QLabel(label)
        text_label.setObjectName("kpiLabel")
        text_label.setStyleSheet(f"font-size: {int(12*s)}px; color: #7f8c8d;")
        vbox.addWidget(text_label)

        # 存储引用以便更新
        card._value_label = value_label
        return card

    def _update_kpi(self, card: QFrame, value: str):
        card._value_label.setText(value)

    # ── 数据刷新 ──────────────────────────────────────────

    def _refresh(self):
        start = self.date_start.date().toString("yyyy-MM-dd")
        end = self.date_end.date().toString("yyyy-MM-dd")

        summary = self.stats.get_summary(start, end)
        self._update_kpi(self.card_total, str(summary["total"]))
        self._update_kpi(self.card_pass, str(summary["pass"]))
        self._update_kpi(self.card_fail, str(summary["fail"]))
        self._update_kpi(self.card_rate, summary["pass_rate_pct"])

        # 每日趋势
        daily = self.stats.get_daily_trend(start, end)
        if daily:
            dates = [d["date"] for d in daily]
            self.line_chart.set_data("每日检测趋势", dates, [
                ("合格", [d["pass"] for d in daily], "#2ecc71"),
                ("不合格", [d["fail"] for d in daily], "#e74c3c"),
            ])

        # 车型统计
        vehicle_data = self.stats.get_vehicle_breakdown(start, end)
        if vehicle_data:
            vehicles = [v["vehicle"] for v in vehicle_data]
            self.bar_vehicle.set_data("车型统计", vehicles, [
                ("合格", [v["pass"] for v in vehicle_data], "#2ecc71"),
                ("不合格", [v["fail"] for v in vehicle_data], "#e74c3c"),
            ])

        # 结果分布饼图
        if summary["total"] > 0:
            self.pie_result.set_data("检测结果分布", [
                ("合格", summary["pass"], "#2ecc71"),
                ("不合格", summary["fail"], "#e74c3c"),
            ])

        # 操作员统计
        operator_data = self.stats.get_operator_stats(start, end)
        if operator_data:
            ops = [o["operator_name"] for o in operator_data]
            self.bar_operator.set_data("操作员统计", ops, [
                ("合格", [o["pass"] for o in operator_data], "#2ecc71"),
                ("不合格", [o["fail"] for o in operator_data], "#e74c3c"),
            ])

    def refresh(self):
        self._refresh()
