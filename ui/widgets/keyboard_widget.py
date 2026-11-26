"""QPainter Turkish Q Virtual Keyboard with Proportional Scaling, Anti-Clipping Legends & Translucent Hand Guide."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.keyboard_engine import KeyboardEngine, KeyRequirement
from core.mastery_engine import MASTERY_BADGES
from core.turkish_text import tr_lower
from ui.themes.theme_manager import FINGER_PALETTE, ThemeManager, ThemeTokens


class KeyboardWidget(QWidget):
    """
    Renders the official Turkish Q keyboard:
    - Maintains true keyboard aspect ratio (~3.15:1) across window resizes and DPI scales.
    - Dynamically sizes keycap fonts using QFontMetrics so labels NEVER clip.
    - Renders an optional semi-transparent two-hand & active-finger guide overlay
      that highlights the exact Turkish Q finger without obscuring keycap characters!
    """

    keyClicked = Signal(str, str)  # (key_id, primary_char)

    def __init__(self, kb_engine: KeyboardEngine, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.kb = kb_engine
        self.setLayoutDirection(Qt.LeftToRight)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(460, 165)
        self.setMaximumHeight(290)
        self.setCursor(Qt.PointingHandCursor)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.physical_type: str = "ansi"
        self.color_mode: str = "mastery"
        self.blind_level: int = 1
        self.dashboard_full_active: bool = False
        self.layer_preview: str = "normal"
        self.show_finger_guide: bool = True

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
        self._rect_by_id: Dict[str, QRectF] = {}

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(820, 235)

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
        show_finger_guide: Optional[bool] = None,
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
        if show_finger_guide is not None:
            self.show_finger_guide = bool(show_finger_guide)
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
            self._flash_timer.start(170 if is_correct else 230)
            self.update()

    def _clear_flash(self) -> None:
        self._flash_key_id = None
        self.update()

    def get_key_visual_state(self, key_def: Dict[str, Any]) -> Dict[str, Any]:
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
        self._rect_by_id.clear()

        visible_keys = self.kb.get_visible_keys(self.physical_type)
        rows: Dict[int, List[Dict[str, Any]]] = {0: [], 1: [], 2: [], 3: [], 4: []}
        for k in visible_keys:
            rows.setdefault(int(k["row"]), []).append(k)

        pad_x, pad_y = 8.0, 6.0
        gap = max(3.0, min(5.0, float(self.width()) * 0.0045))
        avail_w = max(320.0, float(self.width()) - pad_x * 2)
        avail_h = max(140.0, float(self.height()) - pad_y * 2)

        # Preserve true keyboard aspect ratio (~15 key units wide by 5 rows tall)
        max_units = 15.0
        unit_by_w = (avail_w - gap * 13) / max_units
        row_by_h = (avail_h - gap * 4) / 5.0
        unit_w = min(unit_by_w, row_by_h * 1.18)
        row_h = min(row_by_h, unit_w * 0.92)

        total_kb_w = unit_w * max_units + gap * 13
        total_kb_h = row_h * 5 + gap * 4
        start_x = (float(self.width()) - total_kb_w) / 2.0
        start_y = (float(self.height()) - total_kb_h) / 2.0

        for r_idx in range(5):
            x_cursor = start_x
            y_pos = start_y + r_idx * (row_h + gap)
            for k in rows.get(r_idx, []):
                w_units = float(k.get("width", 1.0))
                kw = w_units * unit_w + max(0.0, w_units - 1.0) * gap
                rect = QRectF(x_cursor, y_pos, kw, row_h)
                self._hit_rects.append((rect, k))
                self._rect_by_id[k["id"]] = rect
                self._draw_single_key(painter, rect, k, row_h)
                x_cursor += kw + gap

        if self.show_finger_guide and not self.dashboard_full_active and self.blind_level in (1, 2, 3):
            self._draw_translucent_hand_overlay(painter, start_y + total_kb_h, unit_w, row_h)

    def _draw_single_key(self, painter: QPainter, rect: QRectF, k: Dict[str, Any], row_h: float) -> None:
        vstate = self.get_key_visual_state(k)
        kid = k["id"]
        is_in_scope = vstate["is_in_scope"]
        mastery_lvl = vstate["mastery_level"]
        is_next = vstate["is_next_target"]
        base_ch = k.get("normal", "")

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
            bg_hex = self.tokens.mastery_colors.get(mastery_lvl, self.tokens.mastery_colors["unlearned"])
            bg_color = QColor(bg_hex)

        border_color = QColor(self.tokens.border)
        border_w = 1.1
        if self._flash_key_id == kid:
            border_color = QColor("#10B981" if self._flash_is_correct else "#EF4444")
            border_w = 3.0
        elif is_next:
            border_color = QColor(self.tokens.accent)
            border_w = 2.8

        painter.setPen(QPen(border_color, border_w))
        painter.setBrush(bg_color)
        radius = max(4.0, min(8.0, row_h * 0.18))
        painter.drawRoundedRect(rect, radius, radius)

        if k.get("home_bump"):
            bump_pen = QPen(QColor(self.tokens.text_primary if is_in_scope else self.tokens.text_muted), 1.8)
            painter.setPen(bump_pen)
            cx = rect.center().x()
            by = rect.bottom() - 4.0
            painter.drawLine(int(cx - 5), int(by), int(cx + 5), int(by))

        if self.blind_level == 3:
            return
        if self.blind_level == 2 and not is_next:
            return

        dark_fills = {"very_weak", "proficient", "mastered"} if self.tokens.name != "dark" else {
            "unlearned", "very_weak", "weak", "improving", "normal", "proficient", "mastered"
        }
        if is_in_scope and self.color_mode == "mastery" and not k.get("is_modifier") and mastery_lvl in dark_fills:
            fg = QColor("#FFFFFF")
        else:
            fg = QColor(self.tokens.text_primary)
            fg.setAlphaF(vstate["text_opacity"])

        if k.get("label"):
            main_lbl = k["label"]
        elif self.layer_preview == "shift":
            main_lbl = k.get("shift") or base_ch
        elif self.layer_preview == "altgr":
            main_lbl = k.get("altgr") or ""
        else:
            if base_ch == "i":
                main_lbl = "i·İ"
            elif base_ch == "ı":
                main_lbl = "ı·I"
            elif base_ch.isalpha():
                main_lbl = k.get("shift", base_ch.upper())
            else:
                main_lbl = base_ch

        # Fit font dynamically via FontMetrics so keycap labels NEVER clip even on compact windows!
        base_px = max(9, min(16, int(row_h * 0.36)))
        f_main = QFont("Segoe UI", 10, QFont.DemiBold)
        f_main.setPixelSize(base_px)
        painter.setFont(f_main)
        max_txt_w = max(8.0, rect.width() - 6.0)
        while base_px > 8 and painter.fontMetrics().horizontalAdvance(main_lbl) > max_txt_w:
            base_px -= 1
            f_main.setPixelSize(base_px)
            painter.setFont(f_main)

        painter.setPen(fg)
        painter.drawText(rect.adjusted(2, 1, -2, -2), Qt.AlignCenter, main_lbl)

        sub_px = max(7, min(11, int(row_h * 0.23)))
        f_sub = QFont("Segoe UI", 8)
        f_sub.setPixelSize(sub_px)
        painter.setFont(f_sub)
        sub_fg = QColor(fg)
        sub_fg.setAlphaF(min(fg.alphaF(), 0.72))
        painter.setPen(sub_fg)

        altgr_ch = k.get("altgr", "")
        if altgr_ch and self.layer_preview == "normal" and rect.width() >= 26:
            painter.drawText(rect.adjusted(2, 1, -3, -2), Qt.AlignBottom | Qt.AlignRight, altgr_ch)

        if is_in_scope and self.color_mode == "mastery" and not k.get("is_modifier") and base_ch and rect.width() >= 26:
            badge = MASTERY_BADGES.get(mastery_lvl, "")
            if badge and mastery_lvl != "unlearned":
                painter.drawText(rect.adjusted(3, 1, -2, -1), Qt.AlignTop | Qt.AlignLeft, badge)

    def _draw_translucent_hand_overlay(
        self, painter: QPainter, kb_bottom_y: float, unit_w: float, row_h: float
    ) -> None:
        """
        Draws subtle, semi-transparent Left & Right hand finger guides anchored to home keys
        (`A, S, D, F, Space` and `Space, J, K, L, Ş`), smoothly reaching toward the active target key
        without ever blocking keycap characters!
        """
        anchor_map = {
            "L_PINKY": "AC01",   # a
            "L_RING": "AC02",    # s
            "L_MIDDLE": "AC03",  # d
            "L_INDEX": "AC04",   # f
            "L_THUMB": "SPCE",
            "R_THUMB": "SPCE",
            "R_INDEX": "AC07",   # j
            "R_MIDDLE": "AC08",  # k
            "R_RING": "AC09",    # l
            "R_PINKY": "AC10",   # ş
        }
        next_req = (
            self.kb.resolve_target_char(self.next_target_char, self.physical_type)
            if self.next_target_char
            else None
        )
        active_finger = next_req.finger if next_req else ""
        if active_finger == "THUMB":
            active_finger = "R_THUMB"

        # If Shift is required, opposite-hand pinky holds Shift!
        shift_finger = ""
        if next_req and next_req.need_shift:
            shift_finger = "R_PINKY" if next_req.hand == "L" else "L_PINKY"
        altgr_finger = "R_THUMB" if (next_req and next_req.need_altgr) else ""

        finger_w = max(10.0, unit_w * 0.42)
        palm_y = kb_bottom_y - row_h * 0.12

        for f_name, anchor_id in anchor_map.items():
            anchor_rect = self._rect_by_id.get(anchor_id)
            if not anchor_rect:
                continue

            is_active = (f_name == active_finger) or (f_name == shift_finger) or (f_name == altgr_finger)
            # Determine fingertip destination (resting home key bottom-center, or active target key bottom-center!)
            dest_rect = anchor_rect
            if f_name == active_finger and next_req and next_req.key_id in self._rect_by_id:
                dest_rect = self._rect_by_id[next_req.key_id]
            elif f_name == shift_finger:
                sh_id = "RTSH" if shift_finger == "R_PINKY" else "LFSH"
                dest_rect = self._rect_by_id.get(sh_id, anchor_rect)
            elif f_name == altgr_finger and "ALGR" in self._rect_by_id:
                dest_rect = self._rect_by_id["ALGR"]

            if f_name == "L_THUMB":
                tip_x = dest_rect.left() + dest_rect.width() * 0.34
                base_x = tip_x - unit_w * 0.3
            elif f_name == "R_THUMB":
                tip_x = dest_rect.left() + dest_rect.width() * 0.66
                base_x = tip_x + unit_w * 0.3
            else:
                tip_x = dest_rect.center().x()
                base_x = anchor_rect.center().x()

            # Keep tip positioned near bottom 22% of keycap so center character text is NEVER covered!
            tip_y = dest_rect.bottom() - row_h * 0.16

            base_col = QColor(self.tokens.accent if is_active else self.tokens.text_muted)
            fill_alpha = 0.28 if is_active else 0.09
            stroke_alpha = 0.68 if is_active else 0.18

            fill_c = QColor(base_col)
            fill_c.setAlphaF(fill_alpha)
            pen_c = QColor(base_col)
            pen_c.setAlphaF(stroke_alpha)

            # Draw sleek rounded finger stem from bottom edge toward key tip
            path = QPainterPath()
            path.moveTo(QPointF(base_x - finger_w * 0.45, palm_y))
            path.quadTo(
                QPointF((base_x + tip_x) * 0.5 - finger_w * 0.42, (palm_y + tip_y) * 0.5),
                QPointF(tip_x - finger_w * 0.36, tip_y),
            )
            path.arcTo(QRectF(tip_x - finger_w * 0.36, tip_y - finger_w * 0.36, finger_w * 0.72, finger_w * 0.72), 180, -180)
            path.quadTo(
                QPointF((base_x + tip_x) * 0.5 + finger_w * 0.42, (palm_y + tip_y) * 0.5),
                QPointF(base_x + finger_w * 0.45, palm_y),
            )
            path.closeSubpath()

            painter.setPen(QPen(pen_c, 1.6 if is_active else 1.0))
            painter.setBrush(fill_c)
            painter.drawPath(path)

            if is_active:
                dot_c = QColor(self.tokens.accent)
                dot_c.setAlphaF(0.82)
                painter.setPen(Qt.NoPen)
                painter.setBrush(dot_c)
                painter.drawEllipse(QPointF(tip_x, tip_y), 4.0, 4.0)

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
