from ui_system.theme import build_stylesheet, install_application_font


def test_theme_has_restrained_visuals_and_complete_control_states():
    css = build_stylesheet(1.0).lower()
    assert "gradient" not in css
    assert "border-radius: 20" not in css
    assert "#0a66d8" in css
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


def test_application_font_can_be_loaded(qapp):
    family = install_application_font(qapp)

    assert family
    assert qapp.font().family() == family
