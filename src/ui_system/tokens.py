from dataclasses import dataclass


@dataclass(frozen=True)
class ColorTokens:
    background: str = "#EDF0F3"
    surface: str = "#FCFDFE"
    surface_raised: str = "#FFFFFF"
    surface_subtle: str = "#F2F4F7"
    sidebar: str = "#E5EAF0"
    sidebar_hover: str = "#EEF2F6"
    sidebar_selected: str = "#FFFFFF"
    text: str = "#1D1D1F"
    text_secondary: str = "#555F6A"
    text_tertiary: str = "#737C87"
    separator: str = "#D8DDE3"
    primary: str = "#007AFF"
    success: str = "#278A55"
    warning: str = "#A66A00"
    danger: str = "#C9343C"
    preview: str = "#0A0F15"

    @property
    def panel(self) -> str:
        """Compatibility alias for v0.3 pages during the visual migration."""
        return self.surface

    @property
    def border(self) -> str:
        """Compatibility alias for v0.3 pages during the visual migration."""
        return self.separator


@dataclass(frozen=True)
class SpacingTokens:
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass(frozen=True)
class SizeTokens:
    app_bar_height: int = 48
    navigation_width: int = 188
    status_bar_height: int = 38
    control_height: int = 42
    result_panel_width: int = 270
    table_row_height: int = 44
    radius_control: int = 10
    radius_panel: int = 16
    radius_dialog: int = 18

    @property
    def radius(self) -> int:
        """Compatibility alias for controls still using the v0.2 token name."""
        return self.radius_control


@dataclass(frozen=True)
class TypographyTokens:
    family: str = "Microsoft YaHei UI"
    caption: int = 13
    body: int = 15
    control: int = 15
    section: int = 17
    page: int = 28
    verdict: int = 30


COLORS = ColorTokens()
SPACING = SpacingTokens()
SIZES = SizeTokens()
TYPOGRAPHY = TypographyTokens()
