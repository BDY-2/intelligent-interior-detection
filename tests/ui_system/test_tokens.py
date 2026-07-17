from ui_system.tokens import COLORS, SIZES, SPACING, TYPOGRAPHY


def test_restrained_industrial_palette_is_semantic():
    assert COLORS.background == "#F2F3F5"
    assert COLORS.surface == "#FFFFFF"
    assert COLORS.surface_subtle == "#F7F8FA"
    assert COLORS.sidebar == "#171C22"
    assert COLORS.sidebar_hover == "#242B33"
    assert COLORS.text == "#1D1D1F"
    assert COLORS.text_secondary == "#6E6E73"
    assert COLORS.text_tertiary == "#8E8E93"
    assert COLORS.separator == "#D7DADF"
    assert COLORS.primary == "#0A66D8"
    assert COLORS.success == "#187A48"
    assert COLORS.warning == "#A85F00"
    assert COLORS.danger == "#C9343C"
    assert COLORS.preview == "#10161D"


def test_geometry_and_type_scale_follow_approved_spec():
    assert tuple(vars(SPACING).values()) == (4, 8, 12, 16, 24, 32)
    assert SIZES.app_bar_height == 48
    assert SIZES.navigation_width == 164
    assert SIZES.status_bar_height == 36
    assert SIZES.control_height == 34
    assert SIZES.result_panel_width == 252
    assert (SIZES.radius_control, SIZES.radius_panel, SIZES.radius_dialog) == (6, 8, 10)
    assert (TYPOGRAPHY.caption, TYPOGRAPHY.body, TYPOGRAPHY.control) == (12, 13, 13)
    assert (TYPOGRAPHY.section, TYPOGRAPHY.page, TYPOGRAPHY.verdict) == (15, 20, 24)
