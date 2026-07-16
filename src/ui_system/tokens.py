from dataclasses import dataclass


@dataclass(frozen=True)
class ColorTokens:
    background: str = "#F3F5F7"
    panel: str = "#FFFFFF"
    sidebar: str = "#16212B"
    sidebar_hover: str = "#22313E"
    text: str = "#17212B"
    text_secondary: str = "#5F6B76"
    border: str = "#D8DEE4"
    primary: str = "#1769E0"
    success: str = "#18864B"
    warning: str = "#B56A00"
    danger: str = "#C73737"
    preview: str = "#111820"


@dataclass(frozen=True)
class SpacingTokens:
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24


@dataclass(frozen=True)
class SizeTokens:
    app_bar_height: int = 40
    navigation_width: int = 148
    status_bar_height: int = 34
    control_height: int = 30
    result_panel_width: int = 226
    radius: int = 4


@dataclass(frozen=True)
class TypographyTokens:
    family: str = "Microsoft YaHei UI"
    body: int = 13
    caption: int = 12
    title: int = 18


COLORS = ColorTokens()
SPACING = SpacingTokens()
SIZES = SizeTokens()
TYPOGRAPHY = TypographyTokens()
