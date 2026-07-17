from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAbstractItemView, QTableWidget

from ..tokens import SIZES


class DataTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.ElideRight)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(SIZES.table_row_height)
        self.horizontalHeader().setStretchLastSection(True)
        self.setSortingEnabled(True)
        self.setAccessibleName("数据表格")

    def apply_responsive_metrics(self, metrics) -> None:
        row_height = metrics.table_row_height
        if self.property("inlineActions"):
            row_height = max(row_height, metrics.control_height + 8)
        self.verticalHeader().setDefaultSectionSize(row_height)
