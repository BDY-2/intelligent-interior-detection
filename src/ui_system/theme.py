from .tokens import COLORS, SIZES, TYPOGRAPHY


def px(value: int, scale: float) -> int:
    return max(1, round(value * scale))


def build_stylesheet(dpi_scale: float = 1.0) -> str:
    control = px(SIZES.control_height, dpi_scale)
    radius = px(SIZES.radius, dpi_scale)
    font = px(TYPOGRAPHY.body, dpi_scale)
    return f"""
    * {{ font-family: '{TYPOGRAPHY.family}'; font-size: {font}px; color: {COLORS.text}; }}
    QMainWindow, QDialog, QWidget#AppSurface {{ background: {COLORS.background}; }}
    QLabel[muted='true'] {{ color: {COLORS.text_secondary}; }}
    QPushButton {{ min-height: {control}px; padding: 0 12px; border: 1px solid {COLORS.border}; border-radius: {radius}px; background: {COLORS.panel}; }}
    QPushButton:hover {{ border-color: {COLORS.primary}; }}
    QPushButton:disabled {{ color: #9AA4AE; background: #E9EDF0; border-color: #DDE2E6; }}
    QPushButton[variant='primary'] {{ color: white; background: {COLORS.primary}; border-color: {COLORS.primary}; font-weight: 600; }}
    QPushButton[variant='danger'] {{ color: {COLORS.danger}; border-color: {COLORS.danger}; }}
    QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{ min-height: {control}px; padding: 0 8px; background: white; border: 1px solid {COLORS.border}; border-radius: {radius}px; }}
    QLineEdit:focus, QComboBox:focus {{ border-color: {COLORS.primary}; }}
    QTableWidget, QTableView {{ background: white; alternate-background-color: #F7F9FA; border: 1px solid {COLORS.border}; gridline-color: #E7EBEF; selection-background-color: #DDEBFF; selection-color: {COLORS.text}; }}
    QHeaderView::section {{ min-height: 32px; background: #EEF2F5; border: 0; border-right: 1px solid {COLORS.border}; border-bottom: 1px solid {COLORS.border}; padding: 0 8px; font-weight: 600; }}
    QScrollBar:vertical {{ width: 10px; background: #EEF1F3; }}
    QScrollBar::handle:vertical {{ min-height: 24px; background: #AAB4BD; border-radius: 4px; }}
    QToolTip {{ color: {COLORS.text}; background: white; border: 1px solid {COLORS.border}; }}
    """
