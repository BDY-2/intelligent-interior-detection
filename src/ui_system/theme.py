from __future__ import annotations

from pathlib import Path

from .responsive import ResponsiveMetrics, STANDARD_METRICS
from .tokens import COLORS, SIZES, TYPOGRAPHY


_application_font_family = TYPOGRAPHY.family


def install_application_font(app) -> str:
    """Lock the application to Microsoft YaHei without changing Windows DPI."""
    from PyQt5.QtGui import QFont, QFontDatabase

    global _application_font_family
    candidates = (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
    )
    registered_families = []
    for path in candidates:
        if not path.is_file():
            continue
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id < 0:
            continue
        registered_families.extend(QFontDatabase.applicationFontFamilies(font_id))

    if TYPOGRAPHY.family in registered_families:
        _application_font_family = TYPOGRAPHY.family
    elif registered_families:
        _application_font_family = registered_families[0]
    else:
        _application_font_family = TYPOGRAPHY.family

    font = QFont(_application_font_family)
    font.setPixelSize(STANDARD_METRICS.body_font)
    font.setWeight(QFont.Normal)
    font.setStyleStrategy(QFont.PreferAntialias | QFont.PreferQuality)
    font.setHintingPreference(QFont.PreferFullHinting)
    app.setFont(font)
    return _application_font_family


def _coerce_metrics(metrics=None) -> ResponsiveMetrics:
    if isinstance(metrics, ResponsiveMetrics):
        return metrics
    # Legacy callers passed a DPI multiplier. Qt already uses logical pixels,
    # so ignore that value and avoid multiplying the Windows scale twice.
    return STANDARD_METRICS


def build_stylesheet(metrics: ResponsiveMetrics | None = None) -> str:
    m = _coerce_metrics(metrics)
    return f"""
    * {{ font-family: '{_application_font_family}'; font-size: {m.body_font}px; color: {COLORS.text}; }}
    QMainWindow, QDialog {{ background: {COLORS.background}; }}
    QWidget#AppSurface {{
        background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
            stop:0 {COLORS.background}, stop:0.76 #F0F3F6, stop:1 #E8F3FC);
    }}
    QLabel[muted='true'] {{ color: {COLORS.text_secondary}; font-size: {m.caption_font}px; }}
    QLabel[role='caption'] {{ color: {COLORS.text_secondary}; font-size: {m.caption_font}px; font-weight: 600; }}
    QLabel[role='sectionTitle'] {{ font-size: {m.section_font}px; font-weight: 600; }}
    QLabel[role='pageTitle'] {{ font-size: {m.page_font}px; font-weight: 700; }}
    QLabel[role='verdict'] {{ font-size: {m.verdict_font}px; font-weight: 700; }}
    QLabel[statusTitle='true'] {{ color: #34404C; font-size: {m.caption_font}px; font-weight: 600; }}
    QLabel[statusDetail='true'] {{ color: {COLORS.text_secondary}; font-size: {m.caption_font}px; }}
    QLabel#AnalysisApiStatus {{
        color: {COLORS.warning}; background: #FFF4DF; border: 1px solid #F1DFC0;
        border-radius: 9px; padding: 5px 10px; font-size: {m.caption_font}px;
    }}
    QLabel#AnalysisApiStatus[state='ready'] {{ color: {COLORS.success}; background: #EAF6EF; border-color: #D6EBDD; }}
    QWidget[panel='true'], QFrame[panel='true'] {{
        background: {COLORS.surface}; border: 1px solid #E2E6EA;
        border-radius: {SIZES.radius_panel}px;
    }}
    QDialog {{ border-radius: {SIZES.radius_dialog}px; }}
    QFrame#AuthCard {{ background: white; border: 1px solid #DDE3E9; border-radius: 18px; }}
    QFrame#AuthHero {{
        background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #087FF2,stop:1 #005FC4);
        border: 0; border-top-left-radius: 18px; border-bottom-left-radius: 18px;
    }}
    QLabel#AuthHeroMark {{
        color: #0874DD; background: white; border-radius: 12px;
        font-size: {m.section_font}px; font-weight: 800;
    }}
    QLabel#AuthHeroEyebrow {{ color: #DCEEFF; font-size: {m.caption_font}px; font-weight: 700; }}
    QLabel#AuthHeroTitle {{ color: white; font-size: {m.page_font}px; font-weight: 700; }}
    QLabel#AuthHeroDescription {{ color: #E7F3FF; font-size: {m.caption_font}px; }}
    QWidget#AuthForm {{ background: white; }}

    QGroupBox {{
        margin-top: 12px; padding: 14px 12px 12px 12px;
        background: #F7F9FB; border: 1px solid #E2E6EA; border-radius: 10px;
        font-size: {m.body_font}px; font-weight: 600;
    }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 5px; color: {COLORS.text_secondary}; }}

    QPushButton {{
        min-height: {m.control_height}px; padding: 0 15px;
        border: 1px solid {COLORS.separator}; border-radius: {SIZES.radius_control}px;
        background: {COLORS.surface_subtle}; font-size: {m.body_font}px;
    }}
    QPushButton:hover {{ border-color: #B8C0C9; background: #F8FAFC; }}
    QPushButton:pressed {{ border-color: #AEB8C3; background: #E5E9EE; padding-top: 1px; }}
    QPushButton:focus {{ border: 2px solid {COLORS.primary}; }}
    QPushButton:disabled {{ color: #969DA6; background: #E5E8EC; border-color: #D8DCE1; }}
    QPushButton[variant='primary'] {{
        color: white; border-color: #0874DD; font-weight: 700;
        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1689FF,stop:1 #0074E8);
    }}
    QPushButton[variant='primary']:hover {{ color: white; border-color: #006DDB; background: #087FF2; }}
    QPushButton[variant='primary']:pressed {{ color: white; border-color: #005DBF; background: #0068D5; }}
    QPushButton[variant='secondary'] {{ color: {COLORS.text}; background: {COLORS.surface_subtle}; }}
    QPushButton[variant='danger'] {{ color: {COLORS.danger}; background: transparent; border-color: transparent; }}
    QPushButton[variant='danger']:hover {{ color: #A8222A; background: #FCEBEC; }}
    QPushButton[variant='danger']:pressed {{ color: white; background: {COLORS.danger}; }}
    QPushButton[variant='ghost'] {{ color: #2F4358; background: transparent; border-color: transparent; }}
    QPushButton[variant='ghost']:hover {{ color: {COLORS.primary}; background: #E8F2FC; }}
    QPushButton[variant='ghost']:pressed {{ background: #DCEAF7; }}

    QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{
        min-height: {m.control_height}px; padding: 0 11px;
        background: {COLORS.surface_subtle}; border: 1px solid {COLORS.separator};
        border-radius: {SIZES.radius_control}px; font-size: {m.body_font}px;
        selection-background-color: {COLORS.primary}; selection-color: white;
    }}
    QLineEdit:hover, QComboBox:hover, QDateEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: #B8C0C9; }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border: 2px solid {COLORS.primary}; background: white; }}
    QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{ color: #969DA6; background: #E5E8EC; }}
    QLineEdit[state='error'], QComboBox[state='error'] {{ border: 2px solid {COLORS.danger}; }}
    QComboBox::drop-down {{ border: 0; width: 24px; }}
    QComboBox QAbstractItemView {{ background: white; border: 1px solid {COLORS.separator}; padding: 5px; selection-background-color: #E4F1FE; }}

    QTextEdit, QPlainTextEdit, QListWidget, QListView {{
        background: {COLORS.surface_raised}; border: 1px solid {COLORS.separator};
        border-radius: {SIZES.radius_control}px; padding: 8px;
    }}
    QTextEdit:focus, QPlainTextEdit:focus, QListWidget:focus, QListView:focus {{ border: 2px solid {COLORS.primary}; }}

    QTableWidget, QTableView {{
        background: {COLORS.surface_raised}; alternate-background-color: #F8F9FB;
        border: 1px solid #E1E5E9; border-radius: {SIZES.radius_panel}px;
        gridline-color: #EBEEF1; selection-background-color: #E0EEFC; selection-color: {COLORS.text};
    }}
    QTableWidget::item, QTableView::item {{ padding: 7px 10px; }}
    QTableWidget::item:hover, QTableView::item:hover {{ background: #EEF5FC; }}
    QTableWidget::item:selected, QTableView::item:selected {{ background: #DDEDFC; color: {COLORS.text}; }}
    QTableWidget:focus, QTableView:focus {{ border: 2px solid {COLORS.primary}; }}
    QHeaderView::section {{
        min-height: {m.control_height}px; background: #F3F5F7; border: 0;
        border-right: 1px solid #E4E7EB; border-bottom: 1px solid #DDE1E5;
        padding: 0 10px; font-size: {m.caption_font}px; font-weight: 600;
    }}

    QScrollBar:vertical {{ width: 12px; margin: 2px; background: transparent; }}
    QScrollBar::handle:vertical {{ min-height: 30px; background: #AAB2BC; border-radius: 5px; }}
    QScrollBar::handle:vertical:hover {{ background: #8D97A3; }}
    QScrollBar:horizontal {{ height: 12px; margin: 2px; background: transparent; }}
    QScrollBar::handle:horizontal {{ min-width: 30px; background: #AAB2BC; border-radius: 5px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QSplitter::handle {{ background: transparent; }}
    QToolTip {{ color: {COLORS.text}; background: white; border: 1px solid {COLORS.separator}; padding: 6px 8px; }}
    """
