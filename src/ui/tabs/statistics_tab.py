"""统计分析 Tab — KPI 卡片 + 趋势图 + 维度分析"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QDateEdit, QFrame, QScrollArea,
)
from PyQt5.QtCore import Qt, QDate

from services.stats_service import StatsService
from ui.charts.bar_chart import BarChart
from ui.charts.line_chart import LineChart
from ui.charts.pie_chart import PieChart
from ui_system.effects import apply_soft_shadow
from ui_system.page_header import PageHeader
from ui_system.responsive import ResponsiveMetrics
from ui_system.responsive_layout import apply_panel_layout, apply_workspace_layout
from ui_system.tokens import COLORS, SPACING
from ui_system.widgets.buttons import PrimaryButton
from ui_system.widgets.section import Section


class StatisticsTab(QWidget):
    """管理员统计分析页面"""

    def __init__(self, stats_service: StatsService, parent=None):
        super().__init__(parent)
        self.stats = stats_service
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        self.root_layout = layout
        layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        layout.setSpacing(SPACING.md)
        layout.addWidget(PageHeader("统计分析", "从检测数据中查看趋势、分布与人员表现"))

        filter_panel = QFrame()
        self.filter_panel = filter_panel
        filter_panel.setProperty("panel", True)
        date_layout = QHBoxLayout(filter_panel)
        self.date_layout = date_layout
        date_layout.setContentsMargins(SPACING.lg, SPACING.sm, SPACING.lg, SPACING.sm)
        date_layout.setSpacing(SPACING.sm)
        date_layout.addWidget(QLabel("统计范围"))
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

        self.btn_refresh = PrimaryButton("刷新统计")
        self.btn_refresh.clicked.connect(self._refresh)
        date_layout.addWidget(self.btn_refresh)

        date_layout.addStretch()
        layout.addWidget(filter_panel)
        apply_soft_shadow(filter_panel, blur_radius=22, y_offset=5, alpha=18)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        self.scroll_layout = scroll_layout
        scroll_layout.setContentsMargins(0, 0, SPACING.xs, 0)
        scroll_layout.setSpacing(SPACING.md)

        # KPI 卡片行
        kpi_layout = QHBoxLayout()
        self.kpi_layout = kpi_layout
        kpi_layout.setSpacing(SPACING.md)

        self.card_total = self._make_kpi_card("检测总数", "0", COLORS.primary)
        self.card_pass = self._make_kpi_card("合格数", "0", COLORS.success)
        self.card_fail = self._make_kpi_card("不合格数", "0", COLORS.danger)
        self.card_rate = self._make_kpi_card("合格率", "0%", COLORS.warning)
        self.kpi_cards = [
            self.card_total,
            self.card_pass,
            self.card_fail,
            self.card_rate,
        ]

        kpi_layout.addWidget(self.card_total)
        kpi_layout.addWidget(self.card_pass)
        kpi_layout.addWidget(self.card_fail)
        kpi_layout.addWidget(self.card_rate)
        scroll_layout.addLayout(kpi_layout)

        trend_section = Section("每日检测趋势")
        self.line_chart = LineChart()
        trend_section.content_layout.addWidget(self.line_chart)
        scroll_layout.addWidget(trend_section)

        charts_row = QHBoxLayout()
        self.charts_row = charts_row
        charts_row.setSpacing(SPACING.md)
        vehicle_section = Section("车型分布")
        self.bar_vehicle = BarChart()
        vehicle_section.content_layout.addWidget(self.bar_vehicle)
        result_section = Section("结果分布")
        self.pie_result = PieChart()
        result_section.content_layout.addWidget(self.pie_result)
        charts_row.addWidget(vehicle_section)
        charts_row.addWidget(result_section)
        scroll_layout.addLayout(charts_row)

        operator_section = Section("操作员统计")
        self.bar_operator = BarChart()
        operator_section.content_layout.addWidget(self.bar_operator)
        scroll_layout.addWidget(operator_section)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

    def _make_kpi_card(self, label: str, value: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("KpiCard")
        card.setProperty("panel", True)
        card.setStyleSheet(
            f"""QFrame#KpiCard {{
                background-color: {COLORS.surface};
                border: 1px solid #E2E6EA;
                border-radius: 14px;
            }}"""
        )
        apply_soft_shadow(card, blur_radius=20, y_offset=4, alpha=16)
        card.setFixedHeight(88)
        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        vbox.setSpacing(SPACING.xs)

        value_label = QLabel(value)
        value_label.setObjectName("kpiValue")
        value_label.setProperty("role", "verdict")
        value_label.setStyleSheet(f"color:{accent_color};")
        vbox.addWidget(value_label)

        text_label = QLabel(label)
        text_label.setObjectName("kpiLabel")
        text_label.setProperty("muted", True)
        vbox.addWidget(text_label)

        # 存储引用以便更新
        card._value_label = value_label
        return card

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        apply_workspace_layout(self.root_layout, metrics)
        apply_panel_layout(self.date_layout, metrics, dense=True)
        self.scroll_layout.setSpacing(metrics.content_gap)
        self.kpi_layout.setSpacing(metrics.content_gap)
        self.charts_row.setSpacing(metrics.content_gap)
        for card in self.kpi_cards:
            card.setFixedHeight(104 if metrics.body_font >= 16 else 96)
            card.layout().setContentsMargins(
                metrics.content_gap,
                max(10, metrics.content_gap - 2),
                metrics.content_gap,
                max(10, metrics.content_gap - 2),
            )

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
