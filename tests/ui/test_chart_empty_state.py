from PyQt5.QtGui import QColor

from ui.charts.bar_chart import BarChart


def test_empty_bar_chart_paints_a_white_empty_state(qtbot):
    chart = BarChart()
    qtbot.addWidget(chart)
    chart.resize(500, 300)
    chart.show()
    qtbot.wait(20)

    image = chart.grab().toImage()
    assert QColor(image.pixel(image.width() // 2, image.height() // 2)).name() == "#ffffff"
