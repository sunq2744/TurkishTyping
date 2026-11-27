"""Dedicated 4x5 Right-Hand Numeric Keypad (Numpad) Widget with Bright Skin-Tone Right-Hand Guide."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.mastery_engine import evaluate_accuracy_color_level
from ui.themes.theme_manager import ThemeManager, ThemeTokens

# (id, row, col, row_span, col_span, char, label, finger, home_bump)
NUMPAD_KEYS: List[Tuple[str, int, int, int, int, str, str, str, bool]] = [
    ("NMLK", 0, 0, 1, 1, "", "Num", "R_INDEX", False),
    ("KPDV", 0, 1, 1, 1, "/", "/", "R_MIDDLE", False),
    ("KPMU", 0, 2, 1, 1, "*", "*", "R_RING", False),
    ("KPSU", 0, 3, 1, 1, "-", "-", "R_PINKY", False),

    ("KP7",  1, 0, 1, 1, "7", "7", "R_INDEX", False),
    ("KP8",  1, 1, 1, 1, "8", "8", "R_MIDDLE", False),
    ("KP9",  1, 2, 1, 1, "9", "9", "R_RING", False),
    ("KPAD", 1, 3, 2, 1, "+", "+", "R_PINKY", False),

    ("KP4",  2, 0, 1, 1, "4", "4", "R_INDEX", False),
    ("KP5",  2, 1, 1, 1, "5", "5", "R_MIDDLE", True),
    ("KP6",  2, 2, 1, 1, "6", "6", "R_RING", False),

    ("KP1",  3, 0, 1, 1, "1", "1", "R_INDEX", False),
    ("KP2",  3, 1, 1, 1, "2", "2", "R_MIDDLE", False),
    ("KP3",  3, 2, 1, 1, "3", "3", "R_RING", False),
    ("KPEN", 3, 3, 2, 1, "\n", "Enter", "R_PINKY", False),

    ("KP0",  4, 0, 1, 2, "0", "0", "R_THUMB", False),
    ("KPDL", 4, 2, 1, 1, ".", ".", "R_RING", False),
]

NUMPAD_CHAR_TO_ID: Dict[str, str] = {ch: kid for kid, _, _, _, _, ch, _, _, _ in NUMPAD_KEYS if ch}
NUMPAD_CHAR_TO_ID[" "] = "KPEN"  # Visually map space/submit separator to bottom-right Numpad Enter
NUMPAD_CHAR_TO_FINGER: Dict[str, str] = {ch: f for _, _, _, _, _, ch, _, f, _ in NUMPAD_KEYS if ch}
NUMPAD_CHAR_TO_FINGER[" "] = "R_PINKY"


class NumpadWidget(QWidget):
    """Renders a physical 4x5 Right-Hand Numeric Keypad with accuracy colors and warm skin-tone hand guide."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(260, 195)
        self.setMaximumHeight(285)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.show_finger_guide: bool = True
        self.finger_guide_style: str = "natural"
        self.finger_guide_transparency: int = 45
        self.mastery_color_transparency: int = 15
        self.color_mode: str = "mastery"

        self.char_stats_map: Dict[str, Dict[str, Any]] = {}
        self.active_chars: Set[str] = set()
        self.next_target_char: Optional[str] = None

        self._flash_key_id: Optional[str] = None
        self._flash_is_correct: bool = True
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._clear_flash)
        self._rect_by_id: Dict[str, QRectF] = {}

    def set_theme(self, theme_code: str) -> None:
        self.tokens = ThemeManager.get_tokens(theme_code)
        self.update()

    def configure(
        self,
        color_mode: Optional[str] = None,
        show_finger_guide: Optional[bool] = None,
        finger_guide_style: Optional[str] = None,
        finger_guide_transparency: Optional[int] = None,
        mastery_color_transparency: Optional[int] = None,
    ) -> None:
        if color_mode is not None:
            self.color_mode = color_mode
        if finger_guide_style is not None:
            self.finger_guide_style = finger_guide_style
        if show_finger_guide is not None:
            self.show_finger_guide = bool(show_finger_guide)
        if finger_guide_transparency is not None:
            self.finger_guide_transparency = max(0, min(90, int(finger_guide_transparency)))
        if mastery_color_transparency is not None:
            self.mastery_color_transparency = max(0, min(85, int(mastery_color_transparency)))
        self.update()

    def set_state(
        self,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        active_chars: Optional[Set[str]] = None,
        next_target_char: Optional[str] = "__keep__",
    ) -> None:
        if char_stats_map is not None:
            self.char_stats_map = char_stats_map
        if active_chars is not None:
            self.active_chars = active_chars
        if next_target_char != "__keep__":
            self.next_target_char = next_target_char
        self.update()

    def trigger_feedback(self, ch: str, is_correct: bool) -> None:
        kid = NUMPAD_CHAR_TO_ID.get(ch)
        if kid:
            self._flash_key_id = kid
            self._flash_is_correct = is_correct
            self._flash_timer.start(170 if is_correct else 230)
            self.update()

    def _clear_flash(self) -> None:
        self._flash_key_id = None
        self.update()

    def _hand_alpha(self, base_a: float) -> float:
        opaque_ratio = max(0.10, (100.0 - float(self.finger_guide_transparency)) / 100.0)
        return max(0.04, min(0.95, base_a * (opaque_ratio / 0.55)))

    def _blend_surface(self, fg_hex: str, transparency_pct: int) -> QColor:
        c = QColor(fg_hex)
        s = QColor(self.tokens.bg_surface)
        t = max(0.0, min(0.85, transparency_pct / 100.0))
        return QColor(
            int(c.red() * (1 - t) + s.red() * t),
            int(c.green() * (1 - t) + s.green() * t),
            int(c.blue() * (1 - t) + s.blue() * t),
        )

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        self._rect_by_id.clear()

        extra_bot = 16.0 if (self.show_finger_guide and self.finger_guide_style != "off") else 0.0
        gap = 5.0
        avail_h = max(140.0, float(self.height()) - 14.0 - extra_bot)
        cell_h = (avail_h - gap * 4) / 5.0
        cell_w = min(cell_h * 1.18, (float(self.width()) - 24.0 - gap * 3) / 4.0)
        total_w = cell_w * 4 + gap * 3
        total_h = cell_h * 5 + gap * 4
        sx = (float(self.width()) - total_w) / 2.0
        sy = max(6.0, (float(self.height()) - extra_bot - total_h) / 2.0)

        next_kid = NUMPAD_CHAR_TO_ID.get(self.next_target_char or "", "")

        for kid, r, c, rs, cs, ch, label, _finger, bump in NUMPAD_KEYS:
            x = sx + c * (cell_w + gap)
            y = sy + r * (cell_h + gap)
            w = cs * cell_w + (cs - 1) * gap
            h = rs * cell_h + (rs - 1) * gap
            rect = QRectF(x, y, w, h)
            self._rect_by_id[kid] = rect

            in_scope = (not self.active_chars) or (ch in self.active_chars) or (kid == "KPEN")
            st = self.char_stats_map.get(ch) if ch else None
            lvl = evaluate_accuracy_color_level(int(st.get("attempts", 0)), int(st.get("correct", 0))) if st else "unlearned"

            if self.color_mode == "target_preview":
                bg = QColor(self.tokens.accent) if (in_scope and ch) else QColor(self.tokens.key_inactive_bg)
                if in_scope and ch:
                    bg.setAlphaF(0.18 if self.tokens.name == "light" else 0.30)
            elif not in_scope:
                bg = QColor(self.tokens.key_inactive_bg)
            elif lvl != "unlearned" and ch:
                bg = self._blend_surface(self.tokens.mastery_colors[lvl], self.mastery_color_transparency)
            else:
                bg = QColor(self.tokens.bg_elevated if not ch or ch == "\n" else self.tokens.mastery_colors["unlearned"])

            is_next = (kid == next_kid)
            if self._flash_key_id == kid:
                b_col, b_w = QColor(self.tokens.correct_fg if self._flash_is_correct else self.tokens.error_fg), 2.8
            elif is_next:
                b_col, b_w = QColor(self.tokens.accent), 2.8
            elif self.color_mode == "target_preview" and in_scope and ch:
                b_col, b_w = QColor(self.tokens.accent), 1.8
            else:
                b_col, b_w = QColor(self.tokens.border), 1.1

            p.setPen(QPen(b_col, b_w))
            p.setBrush(bg)
            p.drawRoundedRect(rect, 9.0, 9.0)

            if bump:
                p.setPen(QPen(QColor(self.tokens.text_primary), 1.8))
                p.drawLine(int(rect.center().x() - 6), int(rect.bottom() - 5), int(rect.center().x() + 6), int(rect.bottom() - 5))

            solid_dark = (
                in_scope and self.color_mode != "target_preview" and lvl != "unlearned"
                and self.mastery_color_transparency < 45
                and (lvl in ("very_weak", "proficient", "mastered") or self.tokens.name == "dark")
            )
            fg = QColor("#FFFFFF") if solid_dark else QColor(self.tokens.text_primary)
            if not in_scope:
                fg.setAlphaF(0.32)
            f = QFont("SF Pro Display", 12, QFont.DemiBold)
            f.setPixelSize(max(11, min(16, int(cell_h * 0.36))))
            p.setFont(f)
            p.setPen(fg)
            p.drawText(rect, Qt.AlignCenter, label)

        if self.show_finger_guide and self.finger_guide_style != "off":
            self._draw_right_hand_guide(p, sy + total_h, cell_w, cell_h, next_kid)

    def _draw_right_hand_guide(
        self, p: QPainter, bottom_y: float, cell_w: float, cell_h: float, next_kid: str
    ) -> None:
        if self.finger_guide_style == "minimal":
            r = self._rect_by_id.get(next_kid)
            if r:
                col = QColor("#FF7A59")
                col.setAlphaF(self._hand_alpha(0.85))
                p.setPen(QPen(col, 2.0))
                fill = QColor(col)
                fill.setAlphaF(self._hand_alpha(0.28))
                p.setBrush(fill)
                p.drawRoundedRect(QRectF(r.center().x() - 10, r.bottom() - 10, 20, 6), 3, 3)
            return

        r4 = self._rect_by_id.get("KP4")
        r5 = self._rect_by_id.get("KP5")
        r6 = self._rect_by_id.get("KP6")
        r0 = self._rect_by_id.get("KP0")
        ren = self._rect_by_id.get("KPEN")
        if not (r4 and r5 and r6 and r0 and ren):
            return

        def capsule(p0: QPointF, c: QPointF, p1: QPointF, w: float) -> QPainterPath:
            sp = QPainterPath(p0)
            sp.quadTo(c, p1)
            st = QPainterPathStroker()
            st.setWidth(w)
            st.setCapStyle(Qt.RoundCap)
            st.setJoinStyle(Qt.RoundJoin)
            return st.createStroke(sp)

        active_f = NUMPAD_CHAR_TO_FINGER.get(self.next_target_char or "", "")
        dest_rect = self._rect_by_id.get(next_kid)
        wrist_y = min(float(self.height()) - 2.0, bottom_y + 12.0)
        kn_y = bottom_y - cell_h * 0.55

        palm = QPainterPath()
        palm.addRoundedRect(QRectF(r4.left() + 4, kn_y, ren.right() - r4.left() - 8, max(24.0, wrist_y - kn_y)), 18, 16)

        anchors = [
            ("R_THUMB", r0, cell_w * 0.42),
            ("R_INDEX", r4, cell_w * 0.36),
            ("R_MIDDLE", r5, cell_w * 0.38),
            ("R_RING", r6, cell_w * 0.36),
            ("R_PINKY", ren, cell_w * 0.34),
        ]
        caps = []
        for fn, arect, fw in anchors:
            is_act = fn == active_f and dest_rect is not None
            d = dest_rect if is_act else arect
            tx = d.center().x()
            ty = d.bottom() - max(6.0, cell_h * 0.16)
            kx = arect.center().x() * 0.8 + r5.center().x() * 0.2
            ky = wrist_y - cell_h * 0.28 if fn == "R_THUMB" else kn_y
            cap = capsule(QPointF(kx, ky), QPointF((kx + tx) * 0.5, (ky + ty) * 0.5), QPointF(tx, ty), max(12.0, fw))
            palm = palm.united(cap)
            caps.append((cap, QPointF(tx, ty), is_act))

        skin_fill = QColor("#FAD8C0" if self.tokens.name == "light" else "#E8BEA0")
        skin_fill.setAlphaF(self._hand_alpha(0.32))
        skin_edge = QColor("#C98E6B")
        skin_edge.setAlphaF(self._hand_alpha(0.62))
        p.setPen(QPen(skin_edge, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(skin_fill)
        p.drawPath(palm.simplified())

        for cap, tip, is_act in caps:
            if is_act:
                af = QColor("#FF8A65")
                af.setAlphaF(self._hand_alpha(0.38))
                ap = QColor("#EA580C")
                ap.setAlphaF(self._hand_alpha(0.82))
                p.setPen(QPen(ap, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(af)
                p.drawPath(cap)
                p.drawEllipse(tip, 3.2, 3.2)
