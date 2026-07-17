from __future__ import annotations

from PyQt5.QtWidgets import QLayout

from .responsive import ResponsiveMetrics


def apply_workspace_layout(layout: QLayout, metrics: ResponsiveMetrics) -> None:
    """Apply the shared outer rhythm used by every full-screen workspace."""
    margin = metrics.content_margin
    vertical = max(12, margin - 4)
    layout.setContentsMargins(margin, vertical, margin, vertical)
    layout.setSpacing(metrics.content_gap)


def apply_panel_layout(
    layout: QLayout,
    metrics: ResponsiveMetrics,
    *,
    dense: bool = False,
) -> None:
    """Apply readable, tier-aware insets to a surface without owning its content."""
    horizontal = metrics.content_gap if dense else metrics.content_margin
    vertical = max(8, metrics.content_gap - (4 if dense else 2))
    layout.setContentsMargins(horizontal, vertical, horizontal, vertical)
    layout.setSpacing(max(8, metrics.content_gap - (4 if dense else 2)))
