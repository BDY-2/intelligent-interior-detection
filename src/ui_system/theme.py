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
    control_radius = px(SIZES.radius_control, dpi_scale)
    panel_radius = px(SIZES.radius_panel, dpi_scale)
    dialog_radius = px(SIZES.radius_dialog, dpi_scale)
    font = px(TYPOGRAPHY.body, dpi_scale)
    return f"""
    * {{ font-family: '{_application_font_family}'; font-size: {font}px; color: {COLORS.text}; }}
    QMainWindow, QDialog, QWidget#AppSurface {{ background: {COLORS.background}; }}
    QLabel[muted='true'] {{ color: {COLORS.text_secondary}; }}
    QWidget[panel='true'], QFrame[panel='true'] {{ background: {COLORS.surface}; border: 1px solid {COLORS.separator}; border-radius: {panel_radius}px; }}
    QDialog {{ border-radius: {dialog_radius}px; }}

    QPushButton {{ min-height: {control}px; padding: 0 12px; border: 1px solid {COLORS.separator}; border-radius: {control_radius}px; background: {COLORS.surface}; }}
    QPushButton:hover {{ border-color: {COLORS.primary}; background: {COLORS.surface_subtle}; }}
    QPushButton:pressed {{ border-color: {COLORS.primary}; background: #E8EEF7; }}
    QPushButton:focus {{ border: 2px solid {COLORS.primary}; }}
    QPushButton:disabled {{ color: {COLORS.text_tertiary}; background: #E9EAEC; border-color: {COLORS.separator}; }}
    QPushButton[variant='primary'] {{ color: white; background: {COLORS.primary}; border-color: {COLORS.primary}; font-weight: 600; }}
    QPushButton[variant='primary']:hover {{ color: white; background: #095FC8; border-color: #095FC8; }}
    QPushButton[variant='primary']:pressed {{ color: white; background: #0855B4; border-color: #0855B4; }}
    QPushButton[variant='secondary'] {{ color: {COLORS.text}; background: {COLORS.surface}; border-color: {COLORS.separator}; }}
    QPushButton[variant='danger'] {{ color: {COLORS.danger}; background: {COLORS.surface}; border-color: {COLORS.danger}; }}
    QPushButton[variant='danger']:pressed {{ color: white; background: {COLORS.danger}; }}
    QPushButton[variant='ghost'] {{ color: {COLORS.primary}; background: transparent; border-color: transparent; }}
    QPushButton[variant='ghost']:hover {{ background: #E9F0FA; border-color: transparent; }}
    QPushButton[variant='ghost']:pressed {{ background: #DCE8F7; border-color: transparent; }}

    QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{ min-height: {control}px; padding: 0 8px; background: {COLORS.surface}; border: 1px solid {COLORS.separator}; border-radius: {control_radius}px; selection-background-color: {COLORS.primary}; selection-color: white; }}
    QLineEdit:hover, QComboBox:hover, QDateEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: #B7BBC1; }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border: 2px solid {COLORS.primary}; }}
    QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{ color: {COLORS.text_tertiary}; background: #E9EAEC; }}
    QLineEdit[state='error'], QComboBox[state='error'] {{ border: 2px solid {COLORS.danger}; }}

    QTableWidget, QTableView {{ background: {COLORS.surface}; alternate-background-color: {COLORS.surface_subtle}; border: 1px solid {COLORS.separator}; border-radius: {panel_radius}px; gridline-color: #E8EAED; selection-background-color: #DDEAF8; selection-color: {COLORS.text}; }}
    QTableWidget::item:hover, QTableView::item:hover {{ background: #EDF3FA; }}
    QTableWidget::item:selected, QTableView::item:selected {{ background: #DDEAF8; color: {COLORS.text}; }}
    QTableWidget:focus, QTableView:focus {{ border: 2px solid {COLORS.primary}; }}
    QHeaderView::section {{ min-height: 34px; background: {COLORS.surface_subtle}; border: 0; border-right: 1px solid {COLORS.separator}; border-bottom: 1px solid {COLORS.separator}; padding: 0 8px; font-weight: 600; }}

    QScrollBar:vertical {{ width: 10px; background: #ECEEF1; }}
    QScrollBar::handle:vertical {{ min-height: 24px; background: #A8ADB4; border-radius: 4px; }}
    QToolTip {{ color: {COLORS.text}; background: {COLORS.surface}; border: 1px solid {COLORS.separator}; padding: 4px 6px; }}
    """
