from ui_system.tokens import COLORS, SIZES, SPACING, TYPOGRAPHY


def test_apple_industrial_palette_is_semantic():
    assert COLORS.background == "#EDF0F3"
    assert COLORS.surface == "#FCFDFE"
    assert COLORS.surface_raised == "#FFFFFF"
    assert COLORS.surface_subtle == "#F2F4F7"
    assert COLORS.sidebar == "#E5EAF0"
    assert COLORS.sidebar_hover == "#EEF2F6"
    assert COLORS.sidebar_selected == "#FFFFFF"
    assert COLORS.text == "#1D1D1F"
    assert COLORS.text_secondary == "#555F6A"
    assert COLORS.text_tertiary == "#737C87"
    assert COLORS.separator == "#D8DDE3"
    assert COLORS.primary == "#007AFF"
    assert COLORS.success == "#278A55"
    assert COLORS.warning == "#A66A00"
    assert COLORS.danger == "#C9343C"
    assert COLORS.preview == "#0A0F15"


def test_geometry_and_type_scale_follow_approved_spec():
    assert TYPOGRAPHY.family == "Microsoft YaHei"
    assert tuple(vars(SPACING).values()) == (4, 8, 12, 16, 24, 32)
    assert SIZES.app_bar_height == 48
    assert SIZES.navigation_width == 188
    assert SIZES.status_bar_height == 60
    assert SIZES.control_height == 42
    assert SIZES.result_panel_width == 270
    assert SIZES.table_row_height == 44
    assert (SIZES.radius_control, SIZES.radius_panel, SIZES.radius_dialog) == (10, 16, 18)
    assert (TYPOGRAPHY.caption, TYPOGRAPHY.body, TYPOGRAPHY.control) == (13, 15, 15)
    assert (TYPOGRAPHY.section, TYPOGRAPHY.page, TYPOGRAPHY.verdict) == (17, 28, 30)
