from ui_system.theme import build_stylesheet


def test_theme_has_no_gradient_or_oversized_radius():
    css = build_stylesheet(1.0).lower()
    assert "gradient" not in css
    assert "border-radius: 20" not in css
    assert "#1769e0" in css
