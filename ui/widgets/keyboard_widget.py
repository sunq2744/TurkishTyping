"""QPainter Turkish Q Virtual Keyboard with Proportional Scaling, Anti-Clipping Legends & Translucent Hand Guide."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QConicalGradient, QFont, QMouseEvent, QPainter, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.keyboard_engine import KeyboardEngine, KeyRequirement
from core.mastery_engine import MASTERY_BADGES, evaluate_accuracy_color_level
from core.turkish_text import tr_lower
from ui.themes.theme_manager import ANIM_KEY_FEEDBACK_MS, FINGER_PALETTE, ThemeManager, ThemeTokens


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
        self.finger_guide_style: str = "classic"  # 'classic' (simple bar) or 'off'; rainbow border is ALWAYS ON
        self.finger_guide_transparency: int = 45  # 0% = solid opaque, 45% = translucent, 90% = very faint
        self.mastery_color_transparency: int = 15 # 0% = full pastel, 85% = subtle tint (100 - opacity)
        self.mastery_color_saturation: int = 90   # 20% .. 160% HSV saturation multiplier

        self.char_stats_map: Dict[str, Dict[str, Any]] = {}
        self.active_chars: Set[str] = set()
        self.highlight_new_chars: Set[str] = set()  # Double-emphasis newly added keys in target_preview
        self.selected_custom_chars: Set[str] = set()
        self.next_target_char: Optional[str] = None

        self._flash_key_id: Optional[str] = None
        self._flash_is_correct: bool = True
        self._wrong_key_id: Optional[str] = None    # Actually pressed wrong key flashes red!
        self._pressed_key_id: Optional[str] = None  # Crisp 50ms physical keycap depression
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._clear_flash)
        self._press_timer = QTimer(self)
        self._press_timer.setSingleShot(True)
        self._press_timer.timeout.connect(self._clear_press)

        # Smooth rainbow border animation timer (automatically paused in lightweight/off animation mode)
        self.animations_enabled: bool = True
        self._rainbow_phase: float = 0.0
        self._rainbow_timer = QTimer(self)
        self._rainbow_timer.setInterval(35)
        self._rainbow_timer.timeout.connect(self._on_rainbow_tick)

        self._hit_rects: List[Tuple[QRectF, Dict[str, Any]]] = []
        self._rect_by_id: Dict[str, QRectF] = {}

    def _sync_rainbow_timer(self) -> None:
        want = (
            self.animations_enabled
            and self.isVisible()
            and bool(self.next_target_char)
            and not self.dashboard_full_active
            and self.blind_level in (1, 2, 3)
        )
        if want and not self._rainbow_timer.isActive():
            self._rainbow_timer.start()
        elif not want and self._rainbow_timer.isActive():
            self._rainbow_timer.stop()

    def _on_rainbow_tick(self) -> None:
        self._rainbow_phase = (self._rainbow_phase + 0.018) % 1.0
        if self.isVisible():
            self.update()
        else:
            self._rainbow_timer.stop()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._sync_rainbow_timer()

    def hideEvent(self, event) -> None:
        self._rainbow_timer.stop()
        super().hideEvent(event)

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
        finger_guide_style: Optional[str] = None,
        finger_guide_transparency: Optional[int] = None,
        mastery_color_transparency: Optional[int] = None,
        mastery_color_opacity: Optional[int] = None,
        mastery_color_saturation: Optional[int] = None,
        animations_enabled: Optional[bool] = None,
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
        if finger_guide_style is not None:
            # Normalize legacy styles ('natural', 'minimal', 'rainbow') to clean simple bar ('classic')
            st_norm = "off" if finger_guide_style == "off" else "classic"
            self.finger_guide_style = st_norm
        if finger_guide_transparency is not None:
            self.finger_guide_transparency = max(0, min(90, int(finger_guide_transparency)))
        if mastery_color_opacity is not None:
            op = max(15, min(100, int(mastery_color_opacity)))
            self.mastery_color_transparency = 100 - op
        elif mastery_color_transparency is not None:
            self.mastery_color_transparency = max(0, min(85, int(mastery_color_transparency)))
        if mastery_color_saturation is not None:
            self.mastery_color_saturation = max(20, min(160, int(mastery_color_saturation)))
        if show_finger_guide is not None:
            self.show_finger_guide = bool(show_finger_guide)
            self.finger_guide_style = "classic" if self.show_finger_guide else "off"
        if animations_enabled is not None:
            self.animations_enabled = bool(animations_enabled)
        self.setVisible(self.color_mode != "hidden" and self.blind_level != 4)
        self._sync_rainbow_timer()
        self.update()

    def set_state(
        self,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        active_chars: Optional[Set[str]] = None,
        next_target_char: Optional[str] = "__keep__",
        selected_custom_chars: Optional[Set[str]] = None,
        highlight_new_chars: Optional[Set[str]] = None,
    ) -> None:
        if char_stats_map is not None:
            self.char_stats_map = char_stats_map
        if active_chars is not None:
            self.active_chars = active_chars
        if next_target_char != "__keep__":
            self.next_target_char = next_target_char
        if selected_custom_chars is not None:
            self.selected_custom_chars = selected_custom_chars
        if highlight_new_chars is not None:
            self.highlight_new_chars = {tr_lower(c) if c.isalpha() else c for c in highlight_new_chars}
        self._sync_rainbow_timer()
        self.update()

    def trigger_feedback(
        self,
        typed_or_expected_char: str,
        is_correct: bool,
        typed_char: Optional[str] = None,
    ) -> None:
        req = self.kb.resolve_target_char(typed_or_expected_char, self.physical_type)
        self._flash_key_id = req.key_id if req else None
        self._flash_is_correct = is_correct
        self._wrong_key_id = None
        if not is_correct and typed_char:
            w_req = self.kb.resolve_target_char(typed_char, self.physical_type)
            if w_req and w_req.key_id != self._flash_key_id:
                self._wrong_key_id = w_req.key_id
        # Crisp 50ms physical keycap depression on whichever key was actually pressed
        pressed_id = self._wrong_key_id or self._flash_key_id
        if pressed_id:
            self._pressed_key_id = pressed_id
            self._press_timer.start(ANIM_KEY_FEEDBACK_MS)
        if self._flash_key_id or self._wrong_key_id:
            self._flash_timer.start(140 if is_correct else 220)
            self.update()

    def _clear_press(self) -> None:
        self._pressed_key_id = None
        self.update()

    def _clear_flash(self) -> None:
        self._flash_key_id = None
        self._wrong_key_id = None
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
                or (kid == "SPCE" and self.color_mode != "target_preview")
            )

        st = self.char_stats_map.get(lookup_ch) if lookup_ch else None
        # v1.4 Pure accuracy-only color visualization: 0 attempts -> gray; >=1 attempts -> accuracy % color (100% = blue!)
        if st and int(st.get("attempts", 0)) > 0:
            mastery_level = evaluate_accuracy_color_level(int(st.get("attempts", 0)), int(st.get("correct", 0)))
        else:
            mastery_level = "unlearned"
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

        extra_bottom = (
            16.0
            if (self.show_finger_guide and self.finger_guide_style == "natural" and not self.dashboard_full_active and self.blind_level in (1, 2, 3))
            else 0.0
        )
        pad_x, pad_y = 8.0, 6.0
        gap = max(3.0, min(5.0, float(self.width()) * 0.0045))
        avail_w = max(320.0, float(self.width()) - pad_x * 2)
        avail_h = max(130.0, float(self.height()) - pad_y * 2 - extra_bottom)

        # Preserve true keyboard aspect ratio (~15 key units wide by 5 rows tall)
        max_units = 15.0
        unit_by_w = (avail_w - gap * 13) / max_units
        row_by_h = (avail_h - gap * 4) / 5.0
        unit_w = min(unit_by_w, row_by_h * 1.18)
        row_h = min(row_by_h, unit_w * 0.92)

        total_kb_w = unit_w * max_units + gap * 13
        total_kb_h = row_h * 5 + gap * 4
        start_x = (float(self.width()) - total_kb_w) / 2.0
        start_y = max(pad_y, (float(self.height()) - extra_bottom - total_kb_h) / 2.0)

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

        # Always-ON animated rainbow border on target key(s) — crisp, no dot!
        if not self.dashboard_full_active and self.blind_level in (1, 2, 3) and self.next_target_char:
            self._draw_rainbow_target_border(painter, row_h)

        # Optional Simple Bar finger guide (natural hands & rainbow dots removed per user preference)
        if self.show_finger_guide and self.finger_guide_style != "off" and not self.dashboard_full_active and self.blind_level in (1, 2, 3):
            self._draw_classic_stem_overlay(painter, start_y + total_kb_h, unit_w, row_h)

    def _blend_key_color(self, hex_color: str, transparency_pct: int, apply_saturation: bool = False) -> QColor:
        c = QColor(hex_color)
        if apply_saturation and c.isValid():
            h, s_val, v_val, a_val = c.getHsvF()
            if h >= 0.0:
                sat_mul = max(0.20, min(1.60, self.mastery_color_saturation / 100.0))
                new_s = max(0.0, min(1.0, s_val * sat_mul))
                c = QColor.fromHsvF(h, new_s, v_val, a_val)
        s = QColor(self.tokens.bg_surface)
        t = max(0.0, min(0.85, transparency_pct / 100.0))
        return QColor(
            int(c.red() * (1.0 - t) + s.red() * t),
            int(c.green() * (1.0 - t) + s.green() * t),
            int(c.blue() * (1.0 - t) + s.blue() * t),
        )

    def _draw_single_key(self, painter: QPainter, rect: QRectF, k: Dict[str, Any], row_h: float) -> None:
        vstate = self.get_key_visual_state(k)
        kid = k["id"]
        is_in_scope = vstate["is_in_scope"]
        mastery_lvl = vstate["mastery_level"]
        is_next = vstate["is_next_target"]
        base_ch = k.get("normal", "")

        lookup_ch = tr_lower(base_ch) if base_ch and base_ch.isalpha() else base_ch
        is_new_hl = bool(self.color_mode == "target_preview" and lookup_ch and lookup_ch in self.highlight_new_chars)

        if self._wrong_key_id == kid:
            # Red flash on the actual wrongly pressed key so user immediately sees which wrong key was hit!
            bg_color = QColor(self.tokens.error_bg)
        elif self.color_mode == "target_preview":
            if is_new_hl:
                bg_color = QColor(self.tokens.accent)
            elif is_in_scope and not k.get("is_modifier"):
                bg_color = self._blend_key_color(self.tokens.accent, 78 if self.tokens.name == "light" else 68)
            elif is_in_scope and k.get("is_modifier") and kid in ("LFSH", "RTSH", "ALGR"):
                bg_color = self._blend_key_color(self.tokens.accent, 82 if self.tokens.name == "light" else 72)
            else:
                bg_color = QColor(self.tokens.key_inactive_bg)
        elif not is_in_scope:
            bg_color = QColor(self.tokens.key_inactive_bg)
        elif k.get("is_modifier"):
            bg_color = QColor(self.tokens.bg_elevated)
        elif base_ch and tr_lower(base_ch) in self.selected_custom_chars:
            bg_color = self._blend_key_color(self.tokens.accent, 72)
        elif self.color_mode == "finger":
            bg_color = self._blend_key_color(FINGER_PALETTE.get(k.get("finger", ""), self.tokens.bg_surface), self.mastery_color_transparency)
        elif self.color_mode == "scope":
            bg_color = self._blend_key_color(self.tokens.accent, 75) if is_in_scope else QColor(self.tokens.key_inactive_bg)
        elif self.color_mode == "mono":
            bg_color = QColor(self.tokens.bg_surface)
        else:
            bg_hex = self.tokens.mastery_colors.get(mastery_lvl, self.tokens.mastery_colors["unlearned"])
            if mastery_lvl == "unlearned":
                bg_color = QColor(bg_hex)
            else:
                bg_color = self._blend_key_color(bg_hex, self.mastery_color_transparency, apply_saturation=True)

        border_color = QColor(self.tokens.border)
        border_w = 1.0
        if self._wrong_key_id == kid:
            border_color = QColor(self.tokens.error_fg)
            border_w = 2.8
        elif self._flash_key_id == kid:
            border_color = QColor(self.tokens.correct_fg if self._flash_is_correct else self.tokens.error_fg)
            border_w = 2.6
        elif is_next:
            border_color = QColor(self.tokens.accent)
            border_w = 2.4
        elif is_new_hl:
            border_color = QColor(self.tokens.accent_hover)
            border_w = 2.2
        elif self.color_mode == "target_preview" and is_in_scope and (not k.get("is_modifier") or kid in ("LFSH", "RTSH", "ALGR")):
            border_color = QColor(self.tokens.accent)
            border_w = 1.6

        painter.setPen(QPen(border_color, border_w))
        painter.setBrush(bg_color)
        radius = max(4.5, min(7.5, row_h * 0.16))
        draw_rect = rect.translated(0.0, 1.5) if self._pressed_key_id == kid else rect
        painter.drawRoundedRect(draw_rect, radius, radius)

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

        solid_mastery = (
            is_in_scope
            and self.color_mode == "mastery"
            and not k.get("is_modifier")
            and mastery_lvl != "unlearned"
            and self.mastery_color_transparency < 55
            and self.tokens.name == "dark"
        )
        if self._wrong_key_id == kid:
            fg = QColor(self.tokens.error_fg)
        elif is_new_hl:
            fg = QColor("#FFFFFF")
        elif self.color_mode == "target_preview" and is_in_scope and not k.get("is_modifier"):
            fg = QColor(self.tokens.accent if self.tokens.name == "light" else "#FFFFFF")
        elif solid_mastery:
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

    def _resolve_active_fingers(self) -> Tuple[Optional[KeyRequirement], Set[str], Dict[str, QRectF]]:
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
        primary_f = next_req.finger if next_req else ""
        if primary_f == "THUMB":
            primary_f = "R_THUMB"
        shift_f = ("R_PINKY" if next_req.hand == "L" else "L_PINKY") if (next_req and next_req.need_shift) else ""
        altgr_f = "R_THUMB" if (next_req and next_req.need_altgr) else ""

        active_set = {f for f in (primary_f, shift_f, altgr_f) if f}
        dest_by_finger: Dict[str, QRectF] = {}
        for f_name, aid in anchor_map.items():
            arect = self._rect_by_id.get(aid)
            if not arect:
                continue
            dest = arect
            if f_name == primary_f and next_req and next_req.key_id in self._rect_by_id:
                dest = self._rect_by_id[next_req.key_id]
            elif f_name == shift_f:
                sh_id = "RTSH" if shift_f == "R_PINKY" else "LFSH"
                dest = self._rect_by_id.get(sh_id, arect)
            elif f_name == altgr_f and "ALGR" in self._rect_by_id:
                dest = self._rect_by_id["ALGR"]
            dest_by_finger[f_name] = dest
        return next_req, active_set, dest_by_finger

    def _op(self, base_alpha: float) -> float:
        """
        Convert true Transparency (0% = fully opaque/vivid, 45% = default translucent, 90% = very faint)
        into painter alpha so higher transparency ALWAYS makes the hand guide lighter!
        """
        opaque_ratio = max(0.08, (100.0 - float(self.finger_guide_transparency)) / 100.0)
        scale = opaque_ratio / 0.55
        return max(0.03, min(0.95, base_alpha * scale))

    def _draw_rainbow_target_border(self, painter: QPainter, row_h: float) -> None:
        """Always-ON smooth rotating rainbow border around the active target keycap(s) — zero dot clutter."""
        _, active_set, dest_by_finger = self._resolve_active_fingers()
        phase = self._rainbow_phase
        radius = max(5.0, min(9.0, row_h * 0.20))
        drawn: Set[Tuple[float, float]] = set()
        for f_name in active_set:
            dest = dest_by_finger.get(f_name)
            if not dest:
                continue
            key_pt = (round(dest.left(), 1), round(dest.top(), 1))
            if key_pt in drawn:
                continue
            drawn.add(key_pt)
            grad = QConicalGradient(dest.center(), phase * 360.0)
            for step in range(7):
                rc = QColor.fromHsvF((step / 6.0) % 1.0, 0.80, 1.0)
                grad.setColorAt(step / 6.0, rc)
            painter.setPen(QPen(grad, 2.8))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(dest.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

    def _draw_natural_hands_overlay(
        self, painter: QPainter, kb_bottom_y: float, unit_w: float, row_h: float
    ) -> None:
        """
        Draws a bright, warm skin-tone ergonomic Left & Right hand silhouette with dynamic posture:
        - Hand palm & knuckles subtly shift upward when reaching Top/Number rows and relax downward on Bottom row,
          while resting fingers stay softly poised near Home Row and the active finger curves naturally to target.
        - Bright peach skin palette (`#FADAC3`) + warm coral-peach active highlight (`#FF7A59`) — never robotic blue!
        """
        next_req, active_set, dest_by_finger = self._resolve_active_fingers()
        sp = self._rect_by_id.get("SPCE")
        if not sp:
            return

        anat_scale = {
            "PINKY": (0.48, 0.10),
            "RING": (0.54, -0.02),
            "MIDDLE": (0.58, -0.10),
            "INDEX": (0.56, -0.01),
        }

        def make_capsule(p0: QPointF, ctrl: QPointF, p1: QPointF, width: float) -> QPainterPath:
            spine = QPainterPath(p0)
            spine.quadTo(ctrl, p1)
            stroker = QPainterPathStroker()
            stroker.setWidth(width)
            stroker.setCapStyle(Qt.RoundCap)
            stroker.setJoinStyle(Qt.RoundJoin)
            return stroker.createStroke(spine)

        base_wrist_y = min(float(self.height()) - 3.0, kb_bottom_y + 12.0)
        base_knuckle_y = kb_bottom_y - row_h * 0.56

        # Determine active target row per hand so the palm shifts naturally with Top / Home / Bottom reaches!
        target_row_by_hand = {"L": 2, "R": 2}
        if next_req:
            kdef = self.kb.key_by_id.get(next_req.key_id)
            if kdef:
                h_side = "L" if next_req.hand == "L" else ("R" if next_req.hand == "R" else "")
                if h_side:
                    target_row_by_hand[h_side] = int(kdef.get("row", 2))

        for hand_side in ("L", "R"):
            ordered = (
                [("L_PINKY", "AC01", "PINKY"), ("L_RING", "AC02", "RING"), ("L_MIDDLE", "AC03", "MIDDLE"), ("L_INDEX", "AC04", "INDEX")]
                if hand_side == "L"
                else [("R_INDEX", "AC07", "INDEX"), ("R_MIDDLE", "AC08", "MIDDLE"), ("R_RING", "AC09", "RING"), ("R_PINKY", "AC10", "PINKY")]
            )
            thumb_name = "L_THUMB" if hand_side == "L" else "R_THUMB"

            ref_outer = self._rect_by_id.get("AC01" if hand_side == "L" else "AC10")
            ref_inner = self._rect_by_id.get("AC04" if hand_side == "L" else "AC07")
            if not ref_outer or not ref_inner:
                continue

            # Subtle organic palm shift based on target row (0=number, 1=top, 2=home, 3=bottom)
            t_row = target_row_by_hand[hand_side]
            row_shift_y = {0: -row_h * 0.44, 1: -row_h * 0.24, 2: 0.0, 3: row_h * 0.14, 4: row_h * 0.06}.get(t_row, 0.0)
            knuckle_y = base_knuckle_y + row_shift_y
            wrist_y = min(float(self.height()) - 2.0, base_wrist_y + row_shift_y * 0.55)

            palm_left = min(ref_outer.center().x(), ref_inner.center().x()) - unit_w * 0.30
            palm_right = max(ref_outer.center().x(), ref_inner.center().x()) + unit_w * 0.30
            palm_cx = (palm_left + palm_right) * 0.5 + (unit_w * 0.14 if hand_side == "L" else -unit_w * 0.14)
            palm_rect = QRectF(palm_left, knuckle_y - row_h * 0.08, palm_right - palm_left, max(22.0, wrist_y - knuckle_y + row_h * 0.06))

            silhouette = QPainterPath()
            silhouette.addRoundedRect(palm_rect, unit_w * 0.78, row_h * 0.62)

            finger_capsules: List[Tuple[QPainterPath, QPointF, float, bool]] = []
            for f_name, aid, kind in ordered:
                arect = self._rect_by_id.get(aid)
                drect = dest_by_finger.get(f_name, arect)
                if not arect or not drect:
                    continue
                w_mul, y_nudge = anat_scale[kind]
                fw = max(11.5, unit_w * w_mul)
                is_act = f_name in active_set

                r_tip = fw * 0.50
                tx = drect.center().x()
                ty = drect.bottom() - max(4.5, r_tip * 0.50) + (0.0 if is_act else (row_h * y_nudge + row_shift_y * 0.25))
                kx = arect.center().x() * 0.74 + palm_cx * 0.26
                ky = knuckle_y + (row_h * 0.12 if kind == "PINKY" else (row_h * 0.03 if kind in ("RING", "INDEX") else 0.0))
                # Natural slight outward/inward bend at mid-knuckle depending on target offset
                bend_x = (tx - kx) * 0.22
                ctrl = QPointF(kx + bend_x + (tx - kx) * 0.28, (ky + ty) * 0.5 - (row_h * 0.05 if is_act else 0.0))

                cap = make_capsule(QPointF(kx, ky), ctrl, QPointF(tx, ty), fw)
                silhouette = silhouette.united(cap)
                finger_capsules.append((cap, QPointF(tx, ty), fw, is_act))

            # Natural angled Thumb extending smoothly onto Space / AltGr
            t_dest = dest_by_finger.get(thumb_name, sp)
            t_is_act = thumb_name in active_set
            th_w = max(12.5, unit_w * 0.56)
            if hand_side == "L":
                t_base = QPointF(palm_right - unit_w * 0.22, wrist_y - row_h * 0.30)
                t_tip = QPointF(sp.left() + sp.width() * 0.30, sp.center().y() + row_h * 0.06 + row_shift_y * 0.2)
                t_ctrl = QPointF((t_base.x() + t_tip.x()) * 0.5 + unit_w * 0.12, (t_base.y() + t_tip.y()) * 0.5 - row_h * 0.06)
            else:
                t_base = QPointF(palm_left + unit_w * 0.22, wrist_y - row_h * 0.30)
                tx_r = t_dest.center().x() if (t_is_act and t_dest is not sp) else (sp.left() + sp.width() * 0.70)
                ty_r = (t_dest.center().y() + row_h * 0.06) if (t_is_act and t_dest is not sp) else (sp.center().y() + row_h * 0.06 + row_shift_y * 0.2)
                t_tip = QPointF(tx_r, ty_r)
                t_ctrl = QPointF((t_base.x() + t_tip.x()) * 0.5 - unit_w * 0.12, (t_base.y() + t_tip.y()) * 0.5 - row_h * 0.06)

            thumb_cap = make_capsule(t_base, t_ctrl, t_tip, th_w)
            silhouette = silhouette.united(thumb_cap).simplified()

            hand_has_active = t_is_act or any(fc[3] for fc in finger_capsules)
            # Warm, bright skin-tone palette (never cold slate/blue!)
            skin_fill = QColor("#FADAC3" if self.tokens.name == "light" else "#EBC3A6")
            skin_fill.setAlphaF(self._op(0.38 if hand_has_active else 0.26))
            skin_edge = QColor("#D49772" if self.tokens.name == "light" else "#D9A483")
            skin_edge.setAlphaF(self._op(0.68 if hand_has_active else 0.44))

            painter.setPen(QPen(skin_edge, 1.35, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(skin_fill)
            painter.drawPath(silhouette)

            # Delicate pale-peach fingernails on resting fingers
            rest_nail = QColor("#FFF4EC" if self.tokens.name == "light" else "#FDE8D8")
            rest_nail.setAlphaF(self._op(0.55))
            painter.setPen(QPen(skin_edge, 0.9))
            painter.setBrush(rest_nail)
            for _, tip_pt, fw, is_act in finger_capsules:
                if not is_act:
                    rn = fw * 0.26
                    painter.drawRoundedRect(QRectF(tip_pt.x() - rn, tip_pt.y() - rn * 1.1, rn * 2.0, rn * 1.4), rn * 0.7, rn * 0.7)

            # Warm coral-peach glow on ONLY the active finger
            for cap, tip_pt, fw, is_act in finger_capsules:
                if is_act:
                    af = QColor("#FF9E7D")
                    af.setAlphaF(self._op(0.42))
                    ap = QColor("#EA580C")
                    ap.setAlphaF(self._op(0.84))
                    painter.setPen(QPen(ap, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    painter.setBrush(af)
                    painter.drawPath(cap)

                    rn = fw * 0.28
                    painter.setPen(QPen(QColor("#FFFFFF"), 1.2))
                    painter.setBrush(QColor(255, 245, 238, int(255 * self._op(0.75))))
                    painter.drawRoundedRect(QRectF(tip_pt.x() - rn, tip_pt.y() - rn * 1.15, rn * 2.0, rn * 1.45), rn * 0.7, rn * 0.7)

            if t_is_act:
                af = QColor("#FF9E7D")
                af.setAlphaF(self._op(0.42))
                ap = QColor("#EA580C")
                ap.setAlphaF(self._op(0.84))
                painter.setPen(QPen(ap, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                painter.setBrush(af)
                painter.drawPath(thumb_cap)

    def _draw_classic_stem_overlay(
        self, painter: QPainter, kb_bottom_y: float, unit_w: float, row_h: float
    ) -> None:
        """Classic schematic finger stems kept as an optional selectable style."""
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
            fill_c.setAlphaF(self._op(fill_alpha))
            pen_c = QColor(base_col)
            pen_c.setAlphaF(self._op(stroke_alpha))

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
