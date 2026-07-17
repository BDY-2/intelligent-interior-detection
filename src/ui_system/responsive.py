from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class LayoutTier(str, Enum):
    COMPACT = "compact"
    STANDARD = "standard"
    ROOMY = "roomy"


@dataclass(frozen=True)
class ResponsiveMetrics:
    """Logical-pixel metrics selected from the Qt window width.

    Qt reports window geometry in logical pixels when high-DPI support is active.
    These values must therefore never be multiplied by the Windows scale factor.
    """

    tier: LayoutTier
    navigation_width: int
    result_panel_width: int
    content_margin: int
    content_gap: int
    control_height: int
    table_row_height: int
    caption_font: int
    body_font: int
    section_font: int
    page_font: int
    verdict_font: int


COMPACT_METRICS = ResponsiveMetrics(
    tier=LayoutTier.COMPACT,
    navigation_width=170,
    result_panel_width=238,
    content_margin=16,
    content_gap=12,
    control_height=40,
    table_row_height=42,
    caption_font=12,
    body_font=14,
    section_font=16,
    page_font=26,
    verdict_font=28,
)

STANDARD_METRICS = ResponsiveMetrics(
    tier=LayoutTier.STANDARD,
    navigation_width=188,
    result_panel_width=270,
    content_margin=20,
    content_gap=14,
    control_height=42,
    table_row_height=44,
    caption_font=13,
    body_font=15,
    section_font=17,
    page_font=28,
    verdict_font=30,
)

ROOMY_METRICS = ResponsiveMetrics(
    tier=LayoutTier.ROOMY,
    navigation_width=204,
    result_panel_width=300,
    content_margin=24,
    content_gap=16,
    control_height=44,
    table_row_height=46,
    caption_font=14,
    body_font=16,
    section_font=18,
    page_font=30,
    verdict_font=32,
)


def metrics_for_width(logical_width: int) -> ResponsiveMetrics:
    """Return a readable layout tier for a window width in logical pixels."""
    if logical_width >= 1920:
        return ROOMY_METRICS
    if logical_width >= 1600:
        return STANDARD_METRICS
    return COMPACT_METRICS


def logical_size(physical_width: int, physical_height: int, scale_percent: int) -> tuple[int, int]:
    """Convert a Windows physical display mode to Qt logical dimensions."""
    if physical_width <= 0 or physical_height <= 0:
        raise ValueError("display dimensions must be positive")
    if scale_percent <= 0:
        raise ValueError("scale_percent must be positive")
    factor = scale_percent / 100.0
    return round(physical_width / factor), round(physical_height / factor)
