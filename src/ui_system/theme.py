from pathlib import Path

from .tokens import COLORS, SIZES, TYPOGRAPHY


_application_font_family = TYPOGRAPHY.family


def install_application_font(app) -> str:
    """Install a known Chinese UI font even when Qt cannot discover OS fonts."""
    from PyQt5.QtGui import QFont, QFontDatabase

    global _application_font_family
    candidates = (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\msyhl.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    )
    for path in candidates:
        if not path.is_file():
            continue
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id < 0:
            continue
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            _application_font_family = families[0]
            app.setFont(QFont(_application_font_family, TYPOGRAPHY.body))
            return _application_font_family

    fallback = app.font().family() or TYPOGRAPHY.family
    _application_font_family = fallback
    app.setFont(QFont(fallback, TYPOGRAPHY.body))
    return fallback


def px(value: int, scale: float) -> int:
    return max(1, round(value * scale))


def build_stylesheet(dpi_scale: float = 1.0) -> str:
    control = px(SIZES.control_height, dpi_scale)
    radius = px(SIZES.radius, dpi_scale)
    font = px(TYPOGRAPHY.body, dpi_scale)
    return f"""
    * {{ font-family: '{_application_font_family}'; font-size: {font}px; color: {COLORS.text}; }}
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
