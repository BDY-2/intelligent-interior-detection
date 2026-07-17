from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .effects import apply_soft_shadow


class AuthCard(QFrame):
    """Shared sign-in surface: one restrained brand field plus a readable form."""

    def __init__(self, hero_title: str, hero_description: str, parent=None):
        super().__init__(parent)
        self.setObjectName("AuthCard")
        self.setProperty("panel", True)
        card_layout = QHBoxLayout(self)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)
        card_layout.addWidget(self._build_hero(hero_title, hero_description))

        self.form_container = QWidget()
        self.form_container.setObjectName("AuthForm")
        self.form_layout = QVBoxLayout(self.form_container)
        self.form_layout.setContentsMargins(42, 36, 42, 32)
        self.form_layout.setSpacing(10)
        card_layout.addWidget(self.form_container, 1)
        apply_soft_shadow(self, blur_radius=30, y_offset=8, alpha=28)

    @staticmethod
    def _build_hero(title: str, description: str) -> QFrame:
        hero = QFrame()
        hero.setObjectName("AuthHero")
        hero.setFixedWidth(244)
        layout = QVBoxLayout(hero)
        layout.setContentsMargins(28, 32, 28, 32)
        layout.setSpacing(12)

        mark = QLabel("I")
        mark.setObjectName("AuthHeroMark")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(42, 42)
        layout.addWidget(mark, 0, Qt.AlignLeft)
        layout.addStretch()

        eyebrow = QLabel("VISION QUALITY")
        eyebrow.setObjectName("AuthHeroEyebrow")
        layout.addWidget(eyebrow)
        title_label = QLabel(title)
        title_label.setObjectName("AuthHeroTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)
        description_label = QLabel(description)
        description_label.setObjectName("AuthHeroDescription")
        description_label.setWordWrap(True)
        layout.addWidget(description_label)
        return hero
