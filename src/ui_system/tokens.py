from dataclasses import dataclass


@dataclass(frozen=True)
class ColorTokens:
    background: str = "#F2F3F5"
    surface: str = "#FFFFFF"
    surface_subtle: str = "#F7F8FA"
    sidebar: str = "#171C22"
    sidebar_hover: str = "#242B33"
    text: str = "#1D1D1F"
    text_secondary: str = "#6E6E73"
    text_tertiary: str = "#8E8E93"
    separator: str = "#D7DADF"
    primary: str = "#0A66D8"
    success: str = "#187A48"
    warning: str = "#A85F00"
    danger: str = "#C9343C"
    preview: str = "#10161D"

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
    navigation_width: int = 164
    status_bar_height: int = 36
    control_height: int = 34
    result_panel_width: int = 252
    radius_control: int = 6
    radius_panel: int = 8
    radius_dialog: int = 10

    @property
    def radius(self) -> int:
        """Compatibility alias for controls still using the v0.2 token name."""
        return self.radius_control


@dataclass(frozen=True)
class TypographyTokens:
    family: str = "Microsoft YaHei UI"
    caption: int = 12
    body: int = 13
    control: int = 13
    section: int = 15
    page: int = 20
    verdict: int = 24


COLORS = ColorTokens()
SPACING = SpacingTokens()
SIZES = SizeTokens()
TYPOGRAPHY = TypographyTokens()
