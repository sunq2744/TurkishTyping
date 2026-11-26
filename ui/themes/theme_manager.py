"""Three distinct visual themes (Minimal Light, Comfort Dark, Friendly Learning) + Mastery Colors."""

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
    # Consistent 7-level mastery color semantics across all themes!
    mastery_colors: Dict[str, str]


LIGHT_MASTERY = {
    "unlearned": "#E5E7EB",    # Neutral gray (never red!)
    "very_weak": "#EF4444",    # Deep red
    "weak": "#FCA5A5",         # Soft red
    "improving": "#C4B5FD",    # Red-to-blue mid violet transition
    "normal": "#93C5FD",       # Light blue
    "proficient": "#3B82F6",   # Clear blue
    "mastered": "#1D4ED8",     # Deep royal blue
}

DARK_MASTERY = {
    "unlearned": "#374151",    # Neutral slate gray
    "very_weak": "#B91C1C",
    "weak": "#DC2626",
    "improving": "#6D28D9",
    "normal": "#2563EB",
    "proficient": "#1D4ED8",
    "mastered": "#1E40AF",
}

THEMES: Dict[str, ThemeTokens] = {
    "light": ThemeTokens(
        name="light",
        bg_main="#F6F8FA",
        bg_surface="#FFFFFF",
        bg_elevated="#EEF2F6",
        text_primary="#1E293B",
        text_secondary="#475569",
        text_muted="#94A3B8",
        accent="#2563EB",
        accent_hover="#1D4ED8",
        accent_soft="#DBEAFE",
        border="#CBD5E1",
        radius_px=8,
        btn_radius_px=7,
        btn_padding="7px 14px",
        border_width_px=1,
        correct_fg="#0F766E",
        error_fg="#DC2626",
        error_bg="#FEE2E2",
        key_inactive_bg="#F1F5F9",
        key_inactive_fg="#CBD5E1",
        mastery_colors=LIGHT_MASTERY,
    ),
    "dark": ThemeTokens(
        name="dark",
        bg_main="#14171C",
        bg_surface="#1E222A",
        bg_elevated="#282E38",
        text_primary="#E2E8F0",
        text_secondary="#94A3B8",
        text_muted="#64748B",
        accent="#3B82F6",
        accent_hover="#60A5FA",
        accent_soft="#1E3A8A",
        border="#334155",
        radius_px=8,
        btn_radius_px=7,
        btn_padding="7px 14px",
        border_width_px=1,
        correct_fg="#2DD4BF",
        error_fg="#F87171",
        error_bg="#451A1A",
        key_inactive_bg="#191D24",
        key_inactive_fg="#3E4756",
        mastery_colors=DARK_MASTERY,
    ),
    "friendly": ThemeTokens(
        name="friendly",
        bg_main="#F2FBF6",
        bg_surface="#FFFFFF",
        bg_elevated="#E6F6EC",
        text_primary="#1F352B",
        text_secondary="#496558",
        text_muted="#84A092",
        accent="#16A34A",
        accent_hover="#15803D",
        accent_soft="#DCFCE7",
        border="#BBE5C9",
        radius_px=16,
        btn_radius_px=14,
        btn_padding="9px 18px",
        border_width_px=2,
        correct_fg="#15803D",
        error_fg="#E11D48",
        error_bg="#FFE4E6",
        key_inactive_bg="#EDF7F0",
        key_inactive_fg="#B6CEBF",
        mastery_colors=LIGHT_MASTERY,
    ),
}

FINGER_PALETTE: Dict[str, str] = {
    "L_PINKY": "#FDE68A",
    "L_RING": "#FDBA74",
    "L_MIDDLE": "#A7F3D0",
    "L_INDEX": "#BAE6FD",
    "THUMB": "#E2E8F0",
    "R_INDEX": "#C7D2FE",
    "R_MIDDLE": "#A7F3D0",
    "R_RING": "#FDBA74",
    "R_PINKY": "#FDE68A",
}


class ThemeManager:
    """Builds stylesheet and provides active theme tokens across UI, Keyboard, Charts, and Games."""

    @staticmethod
    def get_tokens(theme_code: str) -> ThemeTokens:
        return THEMES.get(theme_code, THEMES["light"])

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
        QWidget {{
            color: {tokens.text_primary};
            font-family: 'Segoe UI', 'Malgun Gothic', sans-serif;
            font-size: 13px;
        }}
        QFrame#Card, QGroupBox {{
            background-color: {tokens.bg_surface};
            border: {bw}px solid {tokens.border};
            border-radius: {r}px;
        }}
        QGroupBox {{
            margin-top: 10px;
            padding-top: 12px;
            font-weight: 600;
        }}
        QPushButton {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: {bw}px solid {tokens.border};
            border-radius: {br}px;
            padding: {tokens.btn_padding};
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
        QPushButton:checked {{
            background-color: {tokens.accent_soft};
            border-color: {tokens.accent};
            color: {tokens.accent};
        }}
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QTableWidget, QListWidget {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: {max(4, br - 2)}px;
            padding: 5px 8px;
        }}
        QProgressBar {{
            background-color: {tokens.bg_elevated};
            border: 1px solid {tokens.border};
            border-radius: {max(5, br // 2)}px;
            text-align: center;
            min-height: 16px;
        }}
        QProgressBar::chunk {{
            background-color: {tokens.accent};
            border-radius: {max(4, br // 2)}px;
        }}
        QTabWidget::pane {{
            border: 1px solid {tokens.border};
            background: {tokens.bg_surface};
            border-radius: {r}px;
        }}
        QTabBar::tab {{
            background: {tokens.bg_elevated};
            border: 1px solid {tokens.border};
            padding: 7px 14px;
            margin-right: 4px;
            border-top-left-radius: {max(4, br - 2)}px;
            border-top-right-radius: {max(4, br - 2)}px;
        }}
        QTabBar::tab:selected {{
            background: {tokens.bg_surface};
            border-bottom-color: {tokens.bg_surface};
            font-weight: bold;
            color: {tokens.accent};
        }}
        """
