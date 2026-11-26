"""Two refined modern themes (Light & Dark) combining minimal clarity with friendly rounded ergonomics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ThemeTokens:
    name: str
    bg_main: str
    bg_surface: str
    bg_elevated: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_hover: str
    accent_soft: str
    border: str
    radius_px: int
    btn_radius_px: int
    btn_padding: str
    border_width_px: int
    correct_fg: str
    error_fg: str
    error_bg: str
    key_inactive_bg: str
    key_inactive_fg: str
    mastery_colors: Dict[str, str]


LIGHT_MASTERY = {
    "unlearned": "#E2E8F0",    # Neutral gray
    "very_weak": "#DC2626",    # Deep red
    "weak": "#F87171",         # Soft red
    "improving": "#A78BFA",    # Mid violet transition
    "normal": "#60A5FA",       # Light blue
    "proficient": "#2563EB",   # Blue
    "mastered": "#1D4ED8",     # Deep blue
}

DARK_MASTERY = {
    "unlearned": "#334155",    # Neutral dark slate gray
    "very_weak": "#DC2626",
    "weak": "#EF4444",
    "improving": "#7C3AED",
    "normal": "#3B82F6",
    "proficient": "#2563EB",
    "mastered": "#1D4ED8",
}

THEMES: Dict[str, ThemeTokens] = {
    "light": ThemeTokens(
        name="light",
        bg_main="#F4F6F9",
        bg_surface="#FFFFFF",
        bg_elevated="#EDF2F7",
        text_primary="#0F172A",
        text_secondary="#334155",
        text_muted="#64748B",
        accent="#2563EB",
        accent_hover="#1D4ED8",
        accent_soft="#DBEAFE",
        border="#CBD5E1",
        radius_px=12,
        btn_radius_px=10,
        btn_padding="6px 14px",
        border_width_px=1,
        correct_fg="#0D9488",
        error_fg="#DC2626",
        error_bg="#FEE2E2",
        key_inactive_bg="#F1F5F9",
        key_inactive_fg="#94A3B8",
        mastery_colors=LIGHT_MASTERY,
    ),
    "dark": ThemeTokens(
        name="dark",
        bg_main="#11151C",
        bg_surface="#1B222D",
        bg_elevated="#263040",
        text_primary="#F8FAFC",
        text_secondary="#CBD5E1",
        text_muted="#94A3B8",
        accent="#3B82F6",
        accent_hover="#60A5FA",
        accent_soft="#1E3A8A",
        border="#334155",
        radius_px=12,
        btn_radius_px=10,
        btn_padding="6px 14px",
        border_width_px=1,
        correct_fg="#2DD4BF",
        error_fg="#F87171",
        error_bg="#451A1A",
        key_inactive_bg="#161C25",
        key_inactive_fg="#475569",
        mastery_colors=DARK_MASTERY,
    ),
}

FINGER_PALETTE: Dict[str, str] = {
    "L_PINKY": "#FDE68A",
    "L_RING": "#FDBA74",
    "L_MIDDLE": "#A7F3D0",
    "L_INDEX": "#BAE6FD",
    "L_THUMB": "#E2E8F0",
    "THUMB": "#E2E8F0",
    "R_THUMB": "#E2E8F0",
    "R_INDEX": "#C7D2FE",
    "R_MIDDLE": "#A7F3D0",
    "R_RING": "#FDBA74",
    "R_PINKY": "#FDE68A",
}


def normalize_theme_code(code: str) -> str:
    """Safely migrate removed 'friendly' or unknown theme codes to 'light'."""
    if code == "dark":
        return "dark"
    return "light"


class ThemeManager:
    """Builds responsive, non-clipping QSS for Light and Dark themes."""

    @staticmethod
    def get_tokens(theme_code: str) -> ThemeTokens:
        return THEMES[normalize_theme_code(theme_code)]

    @staticmethod
    def build_stylesheet(tokens: ThemeTokens) -> str:
        r = tokens.radius_px
        br = tokens.btn_radius_px
        bw = tokens.border_width_px
        return f"""
        QMainWindow, QDialog {{
            background-color: {tokens.bg_main};
            color: {tokens.text_primary};
        }}
        QScrollArea {{
            background-color: transparent;
            border: none;
        }}
        QWidget#ScrollContent {{
            background-color: transparent;
        }}
        QWidget {{
            color: {tokens.text_primary};
            font-family: 'Segoe UI', 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans', sans-serif;
            font-size: 13px;
        }}
        QFrame#Card, QGroupBox {{
            background-color: {tokens.bg_surface};
            border: {bw}px solid {tokens.border};
            border-radius: {r}px;
        }}
        QFrame#OverlayCard {{
            background-color: {tokens.bg_surface};
            border: 2px solid {tokens.accent};
            border-radius: {r + 2}px;
        }}
        QPushButton {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: {bw}px solid {tokens.border};
            border-radius: {br}px;
            padding: {tokens.btn_padding};
            min-height: 20px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background-color: {tokens.bg_elevated};
            border-color: {tokens.accent};
        }}
        QPushButton#PrimaryBtn {{
            background-color: {tokens.accent};
            color: #FFFFFF;
            border: {bw}px solid {tokens.accent};
        }}
        QPushButton#PrimaryBtn:hover {{
            background-color: {tokens.accent_hover};
        }}
        QPushButton#DangerBtn {{
            background-color: {tokens.error_bg};
            color: {tokens.error_fg};
            border: 1px solid {tokens.error_fg};
        }}
        QPushButton:checked {{
            background-color: {tokens.accent_soft};
            border-color: {tokens.accent};
            color: {"#FFFFFF" if tokens.name == "dark" else tokens.accent};
        }}
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QTableWidget, QListWidget {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: {max(6, br - 2)}px;
            padding: 5px 10px;
            min-height: 20px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            selection-background-color: {tokens.accent_soft};
            selection-color: {"#FFFFFF" if tokens.name == "dark" else tokens.text_primary};
            padding: 4px;
        }}
        QProgressBar {{
            background-color: {tokens.bg_elevated};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: 8px;
            text-align: center;
            min-height: 18px;
        }}
        QProgressBar::chunk {{
            background-color: {tokens.accent};
            border-radius: 7px;
        }}
        QTabWidget::pane {{
            border: 1px solid {tokens.border};
            background: {tokens.bg_surface};
            border-radius: {r}px;
        }}
        QTabBar::tab {{
            background: {tokens.bg_elevated};
            color: {tokens.text_secondary};
            border: 1px solid {tokens.border};
            padding: 7px 14px;
            margin-right: 4px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        }}
        QTabBar::tab:selected {{
            background: {tokens.bg_surface};
            color: {tokens.accent};
            font-weight: bold;
        }}
        """
