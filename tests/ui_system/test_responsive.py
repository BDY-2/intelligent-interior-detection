import pytest

from ui_system.responsive import (
    LayoutTier,
    logical_size,
    metrics_for_width,
)


@pytest.mark.parametrize(
    ("width", "tier", "body", "control", "navigation", "result"),
    (
        (1366, LayoutTier.COMPACT, 14, 40, 170, 238),
        (1707, LayoutTier.STANDARD, 15, 42, 188, 270),
        (1920, LayoutTier.ROOMY, 16, 44, 204, 300),
    ),
)
def test_metrics_follow_readability_breakpoints(
    width, tier, body, control, navigation, result
):
    metrics = metrics_for_width(width)
    assert metrics.tier is tier
    assert metrics.body_font == body
    assert metrics.control_height == control
    assert metrics.navigation_width == navigation
    assert metrics.result_panel_width == result
    assert metrics.caption_font >= 12


def test_2560x1600_at_150_percent_uses_standard_logical_workspace():
    width, height = logical_size(2560, 1600, 150)
    assert (width, height) == (1707, 1067)
    assert metrics_for_width(width).tier is LayoutTier.STANDARD


def test_logical_size_rejects_invalid_display_values():
    with pytest.raises(ValueError):
        logical_size(0, 1080, 100)
    with pytest.raises(ValueError):
        logical_size(1920, 1080, 0)
