from PyQt5.QtGui import QColor

from ui.charts.bar_chart import BarChart
from ui_system.tokens import COLORS
from ui.charts.line_chart import LineChart
from ui.charts.pie_chart import PieChart


def test_empty_bar_chart_paints_a_white_empty_state(qtbot):
    chart = BarChart()
    qtbot.addWidget(chart)
    chart.resize(500, 300)
    chart.show()
    qtbot.wait(20)

    image = chart.grab().toImage()
    assert QColor(image.pixel(image.width() // 2, image.height() // 2)).name() == COLORS.surface.lower()


def test_all_charts_explain_empty_state(qtbot):
    for chart in (BarChart(), LineChart(), PieChart()):
        qtbot.addWidget(chart)
        assert chart.empty_title == "暂无统计数据"
        assert chart.empty_description == "完成检测后，这里将显示趋势与分布"
