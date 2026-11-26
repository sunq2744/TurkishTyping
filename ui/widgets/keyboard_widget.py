"""QPainter Turkish Q Virtual Keyboard (ISO/ANSI, 4-Priority Rendering, Blind Levels, Clickable Keys)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import Qt, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.keyboard_engine import KeyboardEngine, KeyRequirement
from core.mastery_engine import MASTERY_BADGES
from core.turkish_text import tr_lower
from ui.themes.theme_manager import FINGER_PALETTE, ThemeManager, ThemeTokens


class KeyboardWidget(QWidget):
    """
    Renders the official Turkish Q keyboard with strict separation of:
    1. Next target key highlight border + finger indicator
    2. Transient hit/miss border feedback (does NOT alter long-term background mastery)
    3. Active scope vs out-of-scope dimming (unlearned active = neutral gray + crisp text;
       inactive = desaturated background + 32% opacity text)
    4. Long-term 7-stage mastery fill + colorblind-accessible badge symbol
    Always preserves Left-To-Right physical geometry regardless of RTL UI languages.
    """

    keyClicked = Signal(str, str)  # (key_id, primary_char)

    def __init__(self, kb_engine: KeyboardEngine, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.kb = kb_engine
        self.setLayoutDirection(Qt.LeftToRight)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(215)
        self.setCursor(Qt.PointingHandCursor)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.physical_type: str = "ansi"
        self.color_mode: str = "mastery"     # 'mastery', 'finger', 'scope', 'mono', 'hidden'
        self.blind_level: int = 1            # 1: full, 2: next_only, 3: blank_caps, 4: hidden
        self.dashboard_full_active: bool = False  # True on Analytics Dashboard (never dims out-of-scope keys)
        self.layer_preview: str = "normal"   # 'normal', 'shift', 'altgr'

        self.char_stats_map: Dict[str, Dict[str, Any]] = {}
        self.active_chars: Set[str] = set()
        self.selected_custom_chars: Set[str] = set()
        self.next_target_char: Optional[str] = None

        self._flash_key_id: Optional[str] = None
        self._flash_is_correct: bool = True
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._clear_flash)

        self._hit_rects: List[Tuple[QRectF, Dict[str, Any]]] = []

    def set_theme(self, theme_code: str) -> None:
        self.tokens = ThemeManager.get_tokens(theme_code)
        self.update()

    def configure(
        self,
        physical_type: Optional[str] = None,
        color_mode: Optional[str] = None,
        blind_level: Optional[int] = None,
        dashboard_full_active: Optional[bool] = None,
        layer_preview: Optional[str] = None,
    ) -> None:
        if physical_type is not None:
            self.physical_type = physical_type
        if color_mode is not None:
            self.color_mode = color_mode
        if blind_level is not None:
            self.blind_level = int(blind_level)
        if dashboard_full_active is not None:
            self.dashboard_full_active = dashboard_full_active
        if layer_preview is not None:
            self.layer_preview = layer_preview
        self.setVisible(self.color_mode != "hidden" and self.blind_level != 4)
        self.update()

    def set_state(
        self,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        active_chars: Optional[Set[str]] = None,
        next_target_char: Optional[str] = "__keep__",
        selected_custom_chars: Optional[Set[str]] = None,
    ) -> None:
        if char_stats_map is not None:
            self.char_stats_map = char_stats_map
        if active_chars is not None:
            self.active_chars = active_chars
        if next_target_char != "__keep__":
            self.next_target_char = next_target_char
        if selected_custom_chars is not None:
            self.selected_custom_chars = selected_custom_chars
        self.update()

    def trigger_feedback(self, typed_or_expected_char: str, is_correct: bool) -> None:
        req = self.kb.resolve_target_char(typed_or_expected_char, self.physical_type)
        if req:
            self._flash_key_id = req.key_id
            self._flash_is_correct = is_correct
            self._flash_timer.start(180 if is_correct else 240)
            self.update()

    def _clear_flash(self) -> None:
        self._flash_key_id = None
        self.update()

    def get_key_visual_state(self, key_def: Dict[str, Any]) -> Dict[str, Any]:
        """Inspectable helper (also used directly in GUI unit tests TC-22 & TC-23)."""
        kid = key_def["id"]
        base_ch = key_def.get("normal", "")
        lookup_ch = tr_lower(base_ch) if base_ch and base_ch.isalpha() else base_ch

        active_key_ids, need_shift, need_altgr = self.kb.get_active_key_ids(self.active_chars, self.physical_type)
        if self.dashboard_full_active or not self.active_chars:
            is_in_scope = True
        else:
            is_in_scope = (
                kid in active_key_ids
                or (kid in ("LFSH", "RTSH") and need_shift)
                or (kid == "ALGR" and need_altgr)
                or kid == "SPCE"
            )

        st = self.char_stats_map.get(lookup_ch) if lookup_ch else None
        mastery_level = st["mastery_level"] if st else "unlearned"
        text_opacity = 1.0 if is_in_scope else 0.30

        next_req: Optional[KeyRequirement] = (
            self.kb.resolve_target_char(self.next_target_char, self.physical_type)
            if self.next_target_char
            else None
        )
        is_next_target = bool(
            next_req
            and (
                kid == next_req.key_id
                or (next_req.need_shift and kid in ("LFSH", "RTSH"))
                or (next_req.need_altgr and kid == "ALGR")
            )
        )
        return {
            "key_id": kid,
            "is_in_scope": is_in_scope,
            "mastery_level": mastery_level,
            "text_opacity": text_opacity,
            "is_next_target": is_next_target,
        }

    def paintEvent(self, _event) -> None:
        if self.color_mode == "hidden" or self.blind_level == 4:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        self._hit_rects.clear()

        visible_keys = self.kb.get_visible_keys(self.physical_type)
        rows: Dict[int, List[Dict[str, Any]]] = {0: [], 1: [], 2: [], 3: [], 4: []}
        for k in visible_keys:
            rows.setdefault(int(k["row"]), []).append(k)

        pad = 8.0
        gap = 4.5
        avail_w = max(300.0, float(self.width()) - pad * 2)
        avail_h = max(160.0, float(self.height()) - pad * 2)
        max_units = 15.0
        unit_w = (avail_w - gap * 13) / max_units
        row_h = min(44.0, (avail_h - gap * 4) / 5.0)
        total_kb_w = unit_w * max_units + gap * 13
        start_x = (float(self.width()) - total_kb_w) / 2.0
        start_y = (float(self.height()) - (row_h * 5 + gap * 4)) / 2.0

        font_main = QFont("Segoe UI", 11, QFont.DemiBold)
        font_sub = QFont("Segoe UI", 8)

        for r_idx in range(5):
            x_cursor = start_x
            y_pos = start_y + r_idx * (row_h + gap)
            for k in rows.get(r_idx, []):
                kw = float(k.get("width", 1.0)) * unit_w + max(0.0, float(k.get("width", 1.0)) - 1.0) * gap
                rect = QRectF(x_cursor, y_pos, kw, row_h)
                self._hit_rects.append((rect, k))
                self._draw_single_key(painter, rect, k, font_main, font_sub)
                x_cursor += kw + gap

    def _draw_single_key(
        self, painter: QPainter, rect: QRectF, k: Dict[str, Any], font_main: QFont, font_sub: QFont
    ) -> None:
        vstate = self.get_key_visual_state(k)
        kid = k["id"]
        is_in_scope = vstate["is_in_scope"]
        mastery_lvl = vstate["mastery_level"]
        is_next = vstate["is_next_target"]
        base_ch = k.get("normal", "")

        # 4th & 3rd Priority: Long-term Mastery / Mode Color + Active Scope Separation
        if not is_in_scope:
            bg_color = QColor(self.tokens.key_inactive_bg)
        elif k.get("is_modifier"):
            bg_color = QColor(self.tokens.bg_elevated)
        elif base_ch and tr_lower(base_ch) in self.selected_custom_chars:
            bg_color = QColor(self.tokens.accent_soft)
        elif self.color_mode == "finger":
            bg_color = QColor(FINGER_PALETTE.get(k.get("finger", ""), self.tokens.bg_surface))
        elif self.color_mode == "scope":
            bg_color = QColor(self.tokens.accent_soft if is_in_scope else self.tokens.key_inactive_bg)
        elif self.color_mode == "mono":
            bg_color = QColor(self.tokens.bg_surface)
        else:
            # Default: Mastery color mode
            bg_hex = self.tokens.mastery_colors.get(mastery_lvl, self.tokens.mastery_colors["unlearned"])
            bg_color = QColor(bg_hex)

        # 2nd & 1st Priority: Immediate Flash Feedback & Next Target Key Outline
        border_color = QColor(self.tokens.border)
        border_w = 1.1
        if self._flash_key_id == kid:
            border_color = QColor("#10B981" if self._flash_is_correct else "#EF4444")
            border_w = 3.2
        elif is_next:
            border_color = QColor(self.tokens.accent)
            border_w = 3.0

        painter.setPen(QPen(border_color, border_w))
        painter.setBrush(bg_color)
        radius = min(8.0, float(self.tokens.btn_radius_px))
        painter.drawRoundedRect(rect, radius, radius)

        # Home row tactile bump on F & J
        if k.get("home_bump"):
            bump_pen = QPen(QColor(self.tokens.text_primary if is_in_scope else self.tokens.text_muted), 1.8)
            painter.setPen(bump_pen)
            cx = rect.center().x()
            by = rect.bottom() - 5.0
            painter.drawLine(int(cx - 5), int(by), int(cx + 5), int(by))

        # Blind mode check (Level 3 = blank keycaps; Level 2 = show legend ONLY on next target key)
        if self.blind_level == 3:
            return
        if self.blind_level == 2 and not is_next:
            return

        # Determine text color (crisp on active keys, dimmed on inactive keys; white on dark blue/red fills)
        dark_fills = {"very_weak", "proficient", "mastered"} if self.tokens.name != "dark" else {
            "unlearned", "very_weak", "weak", "improving", "normal", "proficient", "mastered"
        }
        if is_in_scope and self.color_mode == "mastery" and not k.get("is_modifier") and mastery_lvl in dark_fills:
            fg = QColor("#FFFFFF")
        else:
            fg = QColor(self.tokens.text_primary)
            fg.setAlphaF(vstate["text_opacity"])

        painter.setPen(fg)
        painter.setFont(font_main)

        if k.get("label"):
            painter.drawText(rect, Qt.AlignCenter, k["label"])
            return

        if self.layer_preview == "shift":
            main_lbl = k.get("shift") or base_ch
        elif self.layer_preview == "altgr":
            main_lbl = k.get("altgr") or ""
        else:
            # Show Turkish uppercase nicely for letters while keeping dotted İ / dotless I unmistakable!
            if base_ch == "i":
                main_lbl = "i / İ"
            elif base_ch == "ı":
                main_lbl = "ı / I"
            elif base_ch.isalpha():
                main_lbl = k.get("shift", base_ch.upper())
            else:
                main_lbl = base_ch

        painter.drawText(rect.adjusted(2, 2, -2, -4), Qt.AlignCenter, main_lbl)

        # Draw AltGr sub-legend in bottom-right & colorblind mastery badge in top-left
        painter.setFont(font_sub)
        sub_fg = QColor(fg)
        sub_fg.setAlphaF(min(fg.alphaF(), 0.72))
        painter.setPen(sub_fg)

        altgr_ch = k.get("altgr", "")
        if altgr_ch and self.layer_preview == "normal":
            painter.drawText(rect.adjusted(3, 2, -4, -2), Qt.AlignBottom | Qt.AlignRight, altgr_ch)

        if is_in_scope and self.color_mode == "mastery" and not k.get("is_modifier") and base_ch:
            badge = MASTERY_BADGES.get(mastery_lvl, "")
            if badge and mastery_lvl != "unlearned":
                painter.drawText(rect.adjusted(4, 2, -2, -2), Qt.AlignTop | Qt.AlignLeft, badge)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            pos = event.position()
            for rect, k in self._hit_rects:
                if rect.contains(pos):
                    ch = k.get("normal", "")
                    if ch and ch != "\n":
                        self.keyClicked.emit(k["id"], ch)
                    break
        super().mousePressEvent(event)
