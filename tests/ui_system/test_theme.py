from ui_system.theme import build_stylesheet, install_application_font


def test_theme_has_apple_material_hierarchy_and_complete_control_states():
    css = build_stylesheet(1.0).lower()
    assert "qlineargradient" in css
    assert "#007aff" in css
    assert "font-size: 15px" in css
    for selector in (
        "qpushbutton:hover",
        "qpushbutton:pressed",
        "qpushbutton:focus",
        "qpushbutton:disabled",
        "qlineedit:focus",
        "qlineedit[state='error']",
        "qtableview::item:selected",
    ):
        assert selector in css


def test_legacy_dpi_argument_is_not_used_as_a_second_scale_factor():
    assert build_stylesheet(1.0) == build_stylesheet(1.5)


def test_application_font_can_be_loaded(qapp):
    family = install_application_font(qapp)

    assert family == "Microsoft YaHei"
    assert qapp.font().family() == family
