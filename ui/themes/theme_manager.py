"""Linear-inspired Premium Design System: Centralized Dark & Light Tokens, Typography, Motion & QSS."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


# Centralized Motion Timings (ms) — fast, restrained, Linear-grade easing
ANIM_KEY_FEEDBACK_MS = 50
ANIM_BUTTON_MS = 90
ANIM_HOVER_MS = 120
ANIM_CARET_MS = 100
ANIM_WORD_SLIDE_MS = 185
ANIM_SIDEBAR_MS = 200
ANIM_PAGE_MS = 220
ANIM_POPUP_MS = 175
ANIM_RESULT_MS = 360

UI_FONT_STACK = "'Inter', 'Pretendard', 'Noto Sans CJK KR', 'SF Pro Text', 'Segoe UI Variable', 'Segoe UI', 'Malgun Gothic', 'Ubuntu', 'DejaVu Sans', sans-serif"
MONO_FONT_FAMILY = "JetBrains Mono"
MONO_FONT_FALLBACKS = (
    "JetBrains Mono",
    "Cascadia Code",
    "Cascadia Mono",
    "Consolas",
    "Ubuntu Mono",
    "Liberation Mono",
    "DejaVu Sans Mono",
    "Noto Sans Mono",
    "D2Coding",
    "Courier New",
)
TURKISH_REQUIRED_CHARS = "çÇğĞıİöÖşŞüÜAaBbZz0123456789"
SAFE_UI_FONT_CANDIDATES = (
    "Malgun Gothic",
    "Pretendard",
    "Inter",
    "Noto Sans CJK KR",
    "Noto Sans KR",
    "Segoe UI Variable",
    "Segoe UI",
    "Ubuntu",
    "Liberation Sans",
    "DejaVu Sans",
    "NanumGothic",
    "Arial",
    "Verdana",
    "Tahoma",
    "Calibri",
)
SAFE_TYPING_FONT_CANDIDATES = (
    "JetBrains Mono",
    "Cascadia Code",
    "Cascadia Mono",
    "Consolas",
    "Ubuntu Mono",
    "Liberation Mono",
    "DejaVu Sans Mono",
    "Noto Sans Mono",
    "D2Coding",
    "Courier New",
    "Lucida Console",
    "Malgun Gothic",
    "Noto Sans CJK KR",
    "Segoe UI",
    "DejaVu Sans",
    "Arial",
    "Verdana",
    "Calibri",
)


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
    "unlearned": "#ECEDF2",    # Neutral Slate Gray (Never practiced)
    "very_weak": "#F5A3A3",    # Muted Rose (< 75%)
    "weak": "#F6C296",         # Muted Amber (75% .. 84.99%)
    "improving": "#CFC3F8",    # Muted Indigo-Lavender (85% .. 89.99%)
    "normal": "#A8D5FA",       # Muted Sky (90% .. 94.99%)
    "proficient": "#96BCFA",   # Muted Periwinkle (95% .. 97.99%)
    "mastered": "#86DFAD",     # Muted Emerald (98% .. 100%)
}

DARK_MASTERY = {
    "unlearned": "#1D1F25",    # Linear Surface Gray (Never practiced)
    "very_weak": "#8F4046",    # Restrained Crimson (< 75%)
    "weak": "#92623D",         # Restrained Amber (75% .. 84.99%)
    "improving": "#5E5499",    # Restrained Indigo (85% .. 89.99%)
    "normal": "#3B6B8C",       # Restrained Slate-Blue (90% .. 94.99%)
    "proficient": "#485E9E",   # Restrained Periwinkle (95% .. 97.99%)
    "mastered": "#2D7A56",     # Restrained Emerald (98% .. 100%)
}

THEMES: Dict[str, ThemeTokens] = {
    "light": ThemeTokens(
        name="light",
        bg_main="#F7F8FA",
        bg_sidebar="#F1F2F6",
        bg_surface="#FFFFFF",
        bg_elevated="#EBEDF2",
        text_primary="#14151A",
        text_secondary="#5B6070",
        text_muted="#8A8F9E",
        accent="#5E6AD2",
        accent_hover="#4E5AC2",
        accent_soft="#ECEEFE",
        border="#E2E4EB",
        radius_px=10,
        btn_radius_px=7,
        btn_padding="6px 12px",
        border_width_px=1,
        correct_fg="#16A34A",
        error_fg="#DC2626",
        error_bg="#FEF2F2",
        key_inactive_bg="#F1F2F6",
        key_inactive_fg="#9CA1B0",
        mastery_colors=LIGHT_MASTERY,
    ),
    "dark": ThemeTokens(
        name="dark",
        bg_main="#101114",
        bg_sidebar="#121317",
        bg_surface="#17181C",
        bg_elevated="#23252C",
        text_primary="#F2F3F5",
        text_secondary="#9498A5",
        text_muted="#6B7080",
        accent="#818CF8",
        accent_hover="#6366F1",
        accent_soft="#22253E",
        border="#2A2C34",
        radius_px=10,
        btn_radius_px=7,
        btn_padding="6px 12px",
        border_width_px=1,
        correct_fg="#4ADE80",
        error_fg="#F87171",
        error_bg="#2E1A1D",
        key_inactive_bg="#141519",
        key_inactive_fg="#535766",
        mastery_colors=DARK_MASTERY,
    ),
}

FINGER_PALETTE: Dict[str, str] = {
    "L_PINKY": "#FDE6C4",
    "L_RING": "#FBD6B6",
    "L_MIDDLE": "#C6F0DA",
    "L_INDEX": "#C9E4FD",
    "L_THUMB": "#E2E4EB",
    "THUMB": "#E2E4EB",
    "R_THUMB": "#E2E4EB",
    "R_INDEX": "#D6DAFE",
    "R_MIDDLE": "#C6F0DA",
    "R_RING": "#FBD6B6",
    "R_PINKY": "#FDE6C4",
}


def normalize_theme_code(code: str) -> str:
    """Safely migrate removed 'friendly' or unknown theme codes to 'light'."""
    if code == "dark":
        return "dark"
    return "light"


def _font_covers_chars(family: str, chars: str) -> bool:
    try:
        from PySide6.QtGui import QFont, QFontMetrics

        fm = QFontMetrics(QFont(family, 14))
        return all(fm.inFont(ch) for ch in chars)
    except Exception:
        return True


def list_safe_ui_fonts() -> List[str]:
    """Return installed UI fonts verified to render every Turkish & Latin glyph cleanly without tofu."""
    try:
        from PySide6.QtGui import QFontDatabase

        avail = set(QFontDatabase.families())
    except Exception:
        avail = set()
    verified: List[str] = []
    for fam in SAFE_UI_FONT_CANDIDATES:
        if fam in avail and _font_covers_chars(fam, TURKISH_REQUIRED_CHARS):
            verified.append(fam)
    return verified or ["Segoe UI", "Malgun Gothic"]


def list_safe_typing_fonts() -> List[str]:
    """Return installed typing fonts verified to render every Turkish special char (çğışöüÇĞİŞÖÜ) cleanly."""
    try:
        from PySide6.QtGui import QFontDatabase

        avail = set(QFontDatabase.families())
    except Exception:
        avail = set()
    verified: List[str] = []
    for fam in SAFE_TYPING_FONT_CANDIDATES:
        if fam in avail and _font_covers_chars(fam, TURKISH_REQUIRED_CHARS):
            verified.append(fam)
    return verified or ["Consolas", "Segoe UI"]


def resolve_mono_font_family() -> str:
    """Pick the best available crisp monospace font on the user's OS (zero network)."""
    try:
        from PySide6.QtGui import QFontDatabase

        avail = set(QFontDatabase.families())
        for fam in MONO_FONT_FALLBACKS:
            if fam in avail and _font_covers_chars(fam, TURKISH_REQUIRED_CHARS):
                return fam
    except Exception:
        pass
    return "Consolas"


def resolve_typing_font_family(pref: str = "") -> str:
    """Resolve user-chosen typing font safely, guaranteeing zero broken Turkish glyphs."""
    if not pref or pref in ("auto", "auto_mono"):
        return resolve_mono_font_family()
    safe = list_safe_typing_fonts()
    if pref in safe:
        return pref
    return resolve_mono_font_family()


class ThemeManager:
    """Builds restrained, high-craft Linear-inspired QSS for Dark and Light themes."""

    @staticmethod
    def get_tokens(theme_code: str) -> ThemeTokens:
        return THEMES[normalize_theme_code(theme_code)]

    @staticmethod
    def build_stylesheet(
        tokens: ThemeTokens,
        ui_font_family: str = "auto",
        ui_font_bold: bool = False,
    ) -> str:
        r = tokens.radius_px
        br = tokens.btn_radius_px
        is_dark = tokens.name == "dark"
        hover_tint = "rgba(255, 255, 255, 0.05)" if is_dark else "rgba(20, 21, 26, 0.045)"
        scroll_thumb = "rgba(255, 255, 255, 0.16)" if is_dark else "rgba(20, 21, 26, 0.16)"
        scroll_hover = "rgba(255, 255, 255, 0.28)" if is_dark else "rgba(20, 21, 26, 0.28)"
        font_stack = UI_FONT_STACK
        if ui_font_family and ui_font_family != "auto":
            safe_fam = ui_font_family.replace("'", "")
            font_stack = f"'{safe_fam}', {UI_FONT_STACK}"
        base_weight = "600" if ui_font_bold else "400"
        btn_weight = "700" if ui_font_bold else "500"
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
            font-family: {font_stack};
            font-size: 13px;
            font-weight: {base_weight};
        }}
        QFrame#Sidebar {{
            background-color: {tokens.bg_sidebar};
            border: none;
            border-right: 1px solid {tokens.border};
        }}
        QFrame#TopContextBar {{
            background-color: {tokens.bg_main};
            border: none;
            border-bottom: 1px solid {tokens.border};
        }}
        QFrame#Card, QGroupBox {{
            background-color: {tokens.bg_surface};
            border: 1px solid {tokens.border};
            border-radius: {r}px;
        }}
        QFrame#OverlayCard {{
            background-color: {tokens.bg_surface};
            border: 1px solid {tokens.border};
            border-radius: {r + 2}px;
        }}
        QPushButton {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: {br}px;
            padding: {tokens.btn_padding};
            min-height: 20px;
            font-weight: {btn_weight};
        }}
        QPushButton:hover {{
            background-color: {tokens.bg_elevated};
            border-color: {tokens.border};
        }}
        QPushButton:pressed {{
            background-color: {tokens.accent_soft};
        }}
        QPushButton#IconGhostBtn {{
            background-color: transparent;
            color: {tokens.text_secondary};
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 4px 6px;
            min-height: 20px;
        }}
        QPushButton#IconGhostBtn:hover {{
            background-color: {hover_tint};
            color: {tokens.text_primary};
            border-color: {tokens.border};
        }}
        QPushButton#NavBtn {{
            background-color: transparent;
            color: {tokens.text_secondary};
            border: 1px solid transparent;
            border-radius: 7px;
            padding: 6px 10px;
            text-align: left;
            font-weight: 500;
        }}
        QPushButton#NavBtn:hover {{
            background-color: {hover_tint};
            color: {tokens.text_primary};
        }}
        QPushButton#NavBtn:checked {{
            background-color: {tokens.bg_elevated};
            border: 1px solid {tokens.border};
            color: {tokens.text_primary};
            font-weight: 600;
        }}
        QPushButton#ProfileBtn {{
            background-color: {tokens.bg_surface};
            color: {tokens.text_primary};
            border: 1px solid {tokens.border};
            border-radius: 7px;
            padding: 6px 10px;
            text-align: left;
            font-weight: 600;
        }}
        QPushButton#ProfileBtn:hover {{
            background-color: {tokens.bg_elevated};
        }}
        QPushButton#PrimaryBtn {{
            background-color: {tokens.accent};
            color: #FFFFFF;
            border: 1px solid {tokens.accent};
            font-weight: 600;
        }}
        QPushButton#PrimaryBtn:hover {{
            background-color: {tokens.accent_hover};
            border-color: {tokens.accent_hover};
        }}
        QPushButton#DangerBtn {{
            background-color: {tokens.error_bg};
            color: {tokens.error_fg};
            border: 1px solid {tokens.error_fg};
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
            border-radius: 7px;
            padding: 5px 10px;
            min-height: 20px;
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {{
            border: 1px solid {tokens.accent};
        }}
        QListWidget::item {{
            padding: 6px 10px;
            border-radius: 6px;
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
            border-radius: 8px;
            selection-background-color: {tokens.accent_soft};
            selection-color: {tokens.accent};
            padding: 4px;
        }}
        QProgressBar {{
            background-color: {tokens.bg_elevated};
            color: {tokens.text_primary};
            border: none;
            border-radius: 4px;
            text-align: center;
            min-height: 12px;
            font-size: 11px;
            font-weight: 600;
        }}
        QProgressBar::chunk {{
            background-color: {tokens.accent};
            border-radius: 4px;
        }}
        QProgressBar#SessionHairlineProgress {{
            background-color: {tokens.bg_elevated};
            border: none;
            border-radius: 2px;
            min-height: 4px;
            max-height: 4px;
        }}
        QProgressBar#SessionHairlineProgress::chunk {{
            background-color: {tokens.accent};
            border-radius: 2px;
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
            border: 1px solid transparent;
            padding: 6px 14px;
            margin-right: 4px;
            margin-bottom: 4px;
            border-radius: 7px;
            font-weight: 500;
        }}
        QTabBar::tab:hover {{
            background: {hover_tint};
            color: {tokens.text_primary};
        }}
        QTabBar::tab:selected {{
            background: {tokens.bg_elevated};
            border-color: {tokens.border};
            color: {tokens.text_primary};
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
            background: {tokens.text_primary};
            border: 1.5px solid {tokens.accent};
            width: 12px;
            height: 12px;
            margin: -5px 0;
            border-radius: 6px;
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 6px;
            margin: 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {scroll_thumb};
            border-radius: 3px;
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
            height: 6px;
            margin: 2px;
        }}
        QScrollBar::handle:horizontal {{
            background: {scroll_thumb};
            border-radius: 3px;
            min-width: 28px;
        }}
        """
