"""全局 QSS 样式表 — 支持缩放因子"""

# 缩放因子: 1.0=基准, 1.2=中, 1.5=大, 1.8=特大
_current_scale = 1.0
_on_scale_changed = None  # 回调: (new_scale) -> None

# 基准字号: 所有 px 值以此为基准再 × scale
BASE_FONT = 13


def set_scale_callback(cb):
    """注册缩放变更回调，用于动态刷新 UI"""
    global _on_scale_changed
    _on_scale_changed = cb


def get_scale() -> float:
    return _current_scale


def scale_value(base: float) -> int:
    """将基准值 × 当前缩放"""
    return int(round(base * _current_scale))


def set_scale(scale: float):
    global _current_scale
    scale = max(0.9, min(2.0, scale))
    scale = round(scale, 1)
    if scale != _current_scale:
        _current_scale = scale
        if _on_scale_changed:
            _on_scale_changed(scale)


def get_stylesheet(scale: float = None) -> str:
    """生成当前缩放级别下的全局 QSS"""
    s = scale or _current_scale

    from ui_system.theme import build_stylesheet
    return build_stylesheet(s)

    def p(base: float) -> int:
        return int(round(base * s))

    fs_base = p(BASE_FONT)

    return f"""
/* ── 全局 ── */
QMainWindow, QDialog {{
    background-color: #f5f6fa;
}}
QWidget {{
    font-family: "Microsoft YaHei", "SimHei", sans-serif;
    font-size: {fs_base}px;
    color: #2c3e50;
}}

/* ── 分组框 ── */
QGroupBox {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(6)}px;
    margin-top: 0;
    padding: {p(12)}px {p(12)}px {p(12)}px {p(12)}px;
    padding-top: {p(28)}px;
    font-weight: bold;
    font-size: {fs_base}px;
}}
QGroupBox::title {{
    subcontrol-origin: padding;
    subcontrol-position: top left;
    left: {p(12)}px;
    top: {p(6)}px;
    padding: {p(2)}px 0;
    color: #1a73e8;
}}

/* ── 按钮 ── */
QPushButton {{
    background-color: #1a73e8;
    color: white;
    border: none;
    border-radius: {p(5)}px;
    padding: {p(8)}px {p(20)}px;
    font-size: {fs_base}px;
    font-weight: bold;
    min-height: {p(26)}px;
}}
QPushButton:hover {{
    background-color: #1557b0;
}}
QPushButton:pressed {{
    background-color: #0d47a1;
}}
QPushButton:disabled {{
    background-color: #bdc3c7;
    color: #ecf0f1;
}}

/* ── 输入框 ── */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(4)}px;
    padding: {p(6)}px {p(8)}px;
    min-height: {p(24)}px;
    font-size: {fs_base}px;
    color: #2c3e50;
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: #1a73e8;
}}
QComboBox::drop-down {{
    border: none;
    padding-right: {p(6)}px;
}}
QComboBox QAbstractItemView {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    font-size: {fs_base}px;
    padding: {p(3)}px;
    selection-background-color: #e8f0fe;
    selection-color: #2c3e50;
}}

/* ── 表格 ── */
QTableWidget, QTableView {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(5)}px;
    font-size: {fs_base}px;
    gridline-color: #f0f0f0;
    selection-background-color: #e8f0fe;
    selection-color: #2c3e50;
    alternate-background-color: #f9fafb;
}}
QTableWidget::item, QTableView::item {{
    padding: {p(4)}px {p(6)}px;
    min-height: {p(22)}px;
}}
QHeaderView::section {{
    background-color: #f5f6fa;
    border: none;
    border-bottom: 2px solid #dcdde1;
    padding: {p(8)}px {p(10)}px;
    font-size: {fs_base}px;
    font-weight: bold;
    color: #2c3e50;
    min-height: {p(22)}px;
}}

/* ── Tab 页 ── */
QTabWidget::pane {{
    border: 1px solid #dcdde1;
    border-radius: {p(5)}px;
    background-color: #ffffff;
}}
QTabBar::tab {{
    background-color: #e8e8e8;
    border: none;
    padding: {p(10)}px {p(22)}px;
    margin-right: {p(2)}px;
    font-size: {fs_base}px;
    color: #7f8c8d;
}}
QTabBar::tab:selected {{
    background-color: #ffffff;
    color: #1a73e8;
    font-weight: bold;
    border-bottom: {p(3)}px solid #1a73e8;
}}
QTabBar::tab:hover:!selected {{
    background-color: #dcdde1;
}}

/* ── 状态栏 ── */
QStatusBar {{
    background-color: #f5f6fa;
    border-top: 1px solid #dcdde1;
    color: #7f8c8d;
    font-size: {p(11)}px;
    padding: {p(2)}px {p(6)}px;
}}

/* ── 菜单栏 ── */
QMenuBar {{
    background-color: #ffffff;
    border-bottom: 1px solid #dcdde1;
    padding: {p(3)}px 0;
    font-size: {fs_base}px;
}}
QMenuBar::item {{
    padding: {p(5)}px {p(10)}px;
    border-radius: {p(3)}px;
}}
QMenuBar::item:selected {{
    background-color: #e8f0fe;
}}
QMenu {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(5)}px;
    padding: {p(5)}px;
    font-size: {fs_base}px;
}}
QMenu::item {{
    padding: {p(8)}px {p(30)}px;
    border-radius: {p(3)}px;
}}
QMenu::item:selected {{
    background-color: #e8f0fe;
}}
QMenu::separator {{
    height: {p(1)}px;
    background: #dcdde1;
    margin: {p(3)}px {p(6)}px;
}}

/* ── 滚动条 ── */
QScrollBar:vertical {{
    background: #f5f6fa;
    width: {p(8)}px;
    border-radius: {p(4)}px;
}}
QScrollBar::handle:vertical {{
    background: #bdc3c7;
    border-radius: {p(4)}px;
    min-height: {p(30)}px;
}}
QScrollBar::handle:vertical:hover {{ background: #95a5a6; }}
QScrollBar:horizontal {{
    background: #f5f6fa;
    height: {p(8)}px;
    border-radius: {p(4)}px;
}}
QScrollBar::handle:horizontal {{
    background: #bdc3c7;
    border-radius: {p(4)}px;
    min-width: {p(30)}px;
}}
QScrollBar::handle:horizontal:hover {{ background: #95a5a6; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}

/* ── 提示 ── */
QToolTip {{
    background-color: #2c3e50;
    color: white;
    border-radius: {p(3)}px;
    padding: {p(5)}px {p(8)}px;
    font-size: {p(12)}px;
}}

/* ── 标签 ── */
QLabel {{
    font-size: {fs_base}px;
}}

/* ── 单选框 / 复选框 ── */
QRadioButton, QCheckBox {{
    font-size: {fs_base}px;
    spacing: {p(6)}px;
}}

/* ── 进度条 ── */
QProgressBar {{
    background-color: #ecf0f1;
    border: none;
    border-radius: {p(3)}px;
    height: {p(10)}px;
    text-align: center;
    font-size: {p(10)}px;
}}
QProgressBar::chunk {{
    background-color: #1a73e8;
    border-radius: {p(3)}px;
}}

/* ── 文本编辑 ── */
QTextEdit, QPlainTextEdit {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(4)}px;
    padding: {p(6)}px;
    font-size: {fs_base}px;
}}

/* ── 列表 ── */
QListWidget, QListView {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(4)}px;
    font-size: {fs_base}px;
    padding: {p(3)}px;
}}
QListWidget::item, QListView::item {{
    padding: {p(5)}px {p(8)}px;
    min-height: {p(22)}px;
}}

/* ── KPI 卡片 ── */
#kpiCard {{
    background-color: #ffffff;
    border: 1px solid #dcdde1;
    border-radius: {p(6)}px;
    padding: {p(16)}px;
}}
#kpiValue {{
    font-size: {p(28)}px;
    font-weight: bold;
}}
#kpiLabel {{
    font-size: {p(12)}px;
    color: #7f8c8d;
}}

/* ── 分隔线 ── */
#separator {{
    background-color: #dcdde1;
    min-height: {p(1)}px;
    max-height: {p(1)}px;
}}
"""


# 兼容旧代码
GLOBAL_STYLESHEET = get_stylesheet(1.0)
