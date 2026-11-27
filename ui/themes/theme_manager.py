"""Apple macOS-inspired Light & Dark themes with refined surfaces, borderless sidebar, hairline dividers, and silky controls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ThemeTokens:
    name: str
    bg_main: str
    bg_sidebar: str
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
    "unlearned": "#EBEBF0",    # Soft Cool Gray (Never practiced)
    "very_weak": "#F7A8A8",    # Pastel Rose (< 75%)
    "weak": "#F9C69F",         # Pastel Peach (75% .. 84.99%)
    "improving": "#D6C2F7",    # Pastel Lavender (85% .. 89.99%)
    "normal": "#A5DFF8",       # Pastel Sky (90% .. 94.99%)
    "proficient": "#9BC8FF",   # Pastel Periwinkle (95% .. 97.99%)
    "mastered": "#7EB6FF",     # Pastel Azure (98% .. 100%)
}

DARK_MASTERY = {
    "unlearned": "#2C2C2E",    # Apple Dark Gray 5 (Never practiced)
    "very_weak": "#B85D60",    # Muted Pastel Rose (< 75%)
    "weak": "#BA7E52",         # Muted Pastel Peach (75% .. 84.99%)
    "improving": "#876EB8",    # Muted Pastel Lavender (85% .. 89.99%)
    "normal": "#4C8FB3",       # Muted Pastel Sky (90% .. 94.99%)
    "proficient": "#4A7FC4",   # Muted Pastel Periwinkle (95% .. 97.99%)
    "mastered": "#3C7AE0",     # Muted Pastel Azure (98% .. 100%)
}

THEMES: Dict[str, ThemeTokens] = {
    "light": ThemeTokens(
        name="light",
        bg_main="#F5F5F7",
        bg_sidebar="#EFEFF4",
        bg_surface="#FFFFFF",
        bg_elevated="#F2F2F7",
        text_primary="#1D1D1F",
        text_secondary="#515154",
        text_muted="#86868B",
        accent="#007AFF",
        accent_hover="#0066D6",
        accent_soft="#DCEBFF",
        border="#E5E5EA",
        radius_px=16,
        btn_radius_px=10,
        btn_padding="7px 14px",
        border_width_px=1,
        correct_fg="#28CD41",
        error_fg="#FF3B30",
        error_bg="#FFEBEA",
        key_inactive_bg="#F2F2F7",
        key_inactive_fg="#AEAEB2",
        mastery_colors=LIGHT_MASTERY,
    ),
    "dark": ThemeTokens(
        name="dark",
        bg_main="#141416",
        bg_sidebar="#19191B",
        bg_surface="#1F1F22",
        bg_elevated="#2C2C2E",
        text_primary="#F5F5F7",
        text_secondary="#AEAEB2",
        text_muted="#8E8E93",
        accent="#0A84FF",
        accent_hover="#409CFF",
        accent_soft="#173252",
        border="#303034",
        radius_px=16,
        btn_radius_px=10,
        btn_padding="7px 14px",
        border_width_px=1,
        correct_fg="#30D158",
        error_fg="#FF453A",
        error_bg="#3A1D1D",
        key_inactive_bg="#1A1A1D",
        key_inactive_fg="#58585E",
        mastery_colors=DARK_MASTERY,
    ),
}

FINGER_PALETTE: Dict[str, str] = {
    "L_PINKY": "#FFE4B5",
    "L_RING": "#FFD1A9",
    "L_MIDDLE": "#C7F0DB",
    "L_INDEX": "#CBE8FF",
    "L_THUMB": "#E5E5EA",
    "THUMB": "#E5E5EA",
    "R_THUMB": "#E5E5EA",
    "R_INDEX": "#D6DBFF",
    "R_MIDDLE": "#C7F0DB",
    "R_RING": "#FFD1A9",
    "R_PINKY": "#FFE4B5",
}


def normalize_theme_code(code: str) -> str:
    """Safely migrate removed 'friendly' or unknown theme codes to 'light'."""
    if code == "dark":
        return "dark"
    return "light"


class ThemeManager:
    """Builds clean Apple macOS-inspired QSS for Light and Dark themes."""

    @staticmethod
    def get_tokens(theme_code: str) -> ThemeTokens:
        return THEMES[normalize_theme_code(theme_code)]

    @staticmethod
    def build_stylesheet(tokens: ThemeTokens) -> str:
        r = tokens.radius_px
        br = tokens.btn_radius_px
        is_dark = tokens.name == "dark"
        hover_tint = "rgba(255, 255, 255, 0.06)" if is_dark else "rgba(0, 0, 0, 0.045)"
        scroll_thumb = "rgba(255, 255, 255, 0.22)" if is_dark else "rgba(0, 0, 0, 0.18)"
        scroll_hover = "rgba(255, 255, 255, 0.36)" if is_dark else "rgba(0, 0, 0, 0.32)"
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
            font-family: 'SF Pro Display', 'Apple SD Gothic Neo', 'Pretendard', 'Segoe UI Variable', 'Segoe UI', 'Malgun Gothic', sans-serif;
            font-size: 13px;
        }}
        QFrame#Sidebar {{
            background-color: {tokens.bg_sidebar};
            border: none;
            border-right: 1px solid {tokens.border};
        }}
        QFrame#Card, QGroupBox {{
            background-color: {tokens.bg_surface};
            border: 1px solid {tokens.border};
            border-radius: {r}px;
        }}
        QFrame#OverlayCard {{
            background-color: {tokens.bg_surface};
            border: 1px solid {tokens.border};
            border-radius: {r + 4}px;
        }}
        QPushButton {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: {br}px;
            padding: {tokens.btn_padding};
            min-height: 20px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            background-color: {tokens.bg_elevated};
        }}
        QPushButton#NavBtn {{
            background-color: transparent;
            color: {tokens.text_secondary};
            border: none;
            border-radius: 10px;
            padding: 8px 12px;
            text-align: left;
            font-weight: 500;
        }}
        QPushButton#NavBtn:hover {{
            background-color: {hover_tint};
            color: {tokens.text_primary};
        }}
        QPushButton#NavBtn:checked {{
            background-color: {tokens.accent_soft};
            color: {tokens.accent};
            font-weight: 600;
        }}
        QPushButton#ProfileBtn {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: 11px;
            padding: 7px 12px;
            font-weight: 600;
        }}
        QPushButton#ProfileBtn:hover {{
            background-color: {tokens.bg_elevated};
        }}
        QPushButton#PrimaryBtn {{
            background-color: {tokens.accent};
            color: #FFFFFF;
            border: none;
            font-weight: 600;
        }}
        QPushButton#PrimaryBtn:hover {{
            background-color: {tokens.accent_hover};
        }}
        QPushButton#DangerBtn {{
            background-color: {tokens.error_bg};
            color: {tokens.error_fg};
            border: none;
            font-weight: 600;
        }}
        QPushButton:checked {{
            background-color: {tokens.accent_soft};
            border: 1px solid {tokens.accent};
            color: {tokens.accent};
            font-weight: 600;
        }}
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QTableWidget, QListWidget {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: 10px;
            padding: 5px 10px;
            min-height: 20px;
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {{
            border: 1.5px solid {tokens.accent};
        }}
        QListWidget::item {{
            padding: 6px 10px;
            border-radius: 8px;
        }}
        QListWidget::item:selected {{
            background-color: {tokens.accent_soft};
            color: {tokens.accent};
            font-weight: 600;
        }}
        QComboBox QAbstractItemView {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: 10px;
            selection-background-color: {tokens.accent_soft};
            selection-color: {tokens.accent};
            padding: 4px;
        }}
        QProgressBar {{
            background-color: {tokens.bg_elevated};
            color: {tokens.text_primary};
            border: none;
            border-radius: 7px;
            text-align: center;
            min-height: 14px;
            font-size: 11px;
            font-weight: 600;
        }}
        QProgressBar::chunk {{
            background-color: {tokens.accent};
            border-radius: 7px;
        }}
        QTabWidget::pane {{
            border: 1px solid {tokens.border};
            background: {tokens.bg_surface};
            border-radius: {r}px;
            padding: 4px;
        }}
        QTabBar::tab {{
            background: transparent;
            color: {tokens.text_secondary};
            border: none;
            padding: 8px 16px;
            margin-right: 4px;
            margin-bottom: 4px;
            border-radius: 10px;
            font-weight: 500;
        }}
        QTabBar::tab:hover {{
            background: {hover_tint};
            color: {tokens.text_primary};
        }}
        QTabBar::tab:selected {{
            background: {tokens.accent_soft};
            color: {tokens.accent};
            font-weight: 600;
        }}
        QSlider::groove:horizontal {{
            height: 4px;
            background: {tokens.border};
            border-radius: 2px;
        }}
        QSlider::sub-page:horizontal {{
            background: {tokens.accent};
            border-radius: 2px;
        }}
        QSlider::handle:horizontal {{
            background: #FFFFFF;
            border: 1.5px solid {tokens.accent};
            width: 14px;
            height: 14px;
            margin: -6px 0;
            border-radius: 7px;
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 8px;
            margin: 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {scroll_thumb};
            border-radius: 4px;
            min-height: 28px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {scroll_hover};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            height: 0px;
            width: 0px;
        }}
        QScrollBar:horizontal {{
            background: transparent;
            height: 8px;
            margin: 2px;
        }}
        QScrollBar::handle:horizontal {{
            background: {scroll_thumb};
            border-radius: 4px;
            min-width: 28px;
        }}
        """
