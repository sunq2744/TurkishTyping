"""Gaze-Fixed Key Position Drill Widget with smooth non-blocking slide animation and localized finger prompt."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.i18n import I18nManager
from core.keyboard_engine import KeyboardEngine
from core.turkish_text import tr_upper
from core.typing_engine import TypingEngine
from ui.themes.theme_manager import ThemeManager, ThemeTokens, resolve_typing_font_family


class _GazeCarouselCanvas(QWidget):
    """
    Renders the fixed-center target character card, faded history on the left,
    and upcoming characters on the right with smooth OutCubic slide transitions.
    Always stays Left-To-Right for Turkish typing consistency.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMinimumHeight(130)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.engine: Optional[TypingEngine] = None
        self.font_family: str = resolve_typing_font_family("auto_mono")
        self.font_bold: bool = False
        self.animations_enabled: bool = True
        self._slide_offset: float = 0.0   # 1.0 -> 0.0 as next card glides from right into center

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(190)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.OutExpo)
        self._anim.valueChanged.connect(self._on_anim_step)

        self._feedback_state: Optional[bool] = None
        self._fb_timer = QTimer(self)
        self._fb_timer.setSingleShot(True)
        self._fb_timer.timeout.connect(self._clear_feedback)

    def _on_anim_step(self, val: object) -> None:
        self._slide_offset = float(val)
        self.update()

    def trigger_advance(self, is_correct: bool) -> None:
        self._feedback_state = is_correct
        self._fb_timer.start(160 if is_correct else 230)
        if is_correct and self.animations_enabled:
            self._anim.stop()
            self._slide_offset = 1.0
            self._anim.start()
        else:
            self._slide_offset = 0.0
            self.update()

    def _clear_feedback(self) -> None:
        self._feedback_state = None
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        if not self.engine or not self.engine.target_text:
            return

        w = float(self.width())
        h = float(self.height())
        cx = w / 2.0
        cy = h / 2.0

        # Scale card dimensions dynamically to available height & width so nothing ever clips!
        focal_size = max(72.0, min(116.0, h * 0.72, w * 0.16))
        side_size = focal_size * 0.68
        step_x = focal_size * 0.96

        target = self.engine.target_text
        cur_idx = self.engine.cursor
        typed_buf = self.engine.typed_buffer
        has_mixed_case = any(c.isalpha() and c.isupper() for c in target)

        # Draw subtle center reticle ticks above & below focal position so eyes stay Effortlessly anchored
        tick_pen = QPen(QColor(self.tokens.accent), 2.0)
        p.setPen(tick_pen)
        p.drawLine(int(cx), int(max(4.0, cy - focal_size / 2 - 10)), int(cx), int(max(8.0, cy - focal_size / 2 - 3)))
        p.drawLine(int(cx), int(min(h - 4.0, cy + focal_size / 2 + 10)), int(cx), int(min(h - 8.0, cy + focal_size / 2 + 3)))

        # Render neighbor slots from outer to inner, then focal slot on top
        for rel in (-3, -2, -1, 4, 3, 2, 1, 0):
            idx = cur_idx + rel
            if idx < 0 or idx >= len(target):
                continue

            ch = target[idx]
            if ch == " ":
                disp_ch = "␣"
            elif has_mixed_case:
                disp_ch = ch  # Preserve exact case (O vs o, İ vs i, I vs ı) so uppercase & lowercase never confuse!
            else:
                disp_ch = tr_upper(ch) if ch.isalpha() else ch
            visual_rel = float(rel) + self._slide_offset

            if rel == 0:
                # Silky Apple OutExpo scale-in & soft depth halo
                box_s = focal_size * (1.0 - self._slide_offset * 0.10)
                card_x = cx + visual_rel * step_x - box_s / 2.0
                card_y = cy - box_s / 2.0
                rect = QRectF(card_x, card_y, box_s, box_s)

                # Soft ambient elevation shadow
                sh_col = QColor(0, 0, 0, 18 if self.tokens.name == "light" else 52)
                p.setPen(Qt.NoPen)
                p.setBrush(sh_col)
                p.drawRoundedRect(rect.adjusted(0, 4, 0, 4), 20, 20)

                if self._feedback_state is False or self.engine.blocked_on_error:
                    border_col = QColor(self.tokens.error_fg)
                    bg_col = QColor(self.tokens.error_bg)
                    bw = 2.6
                elif self._feedback_state is True:
                    border_col = QColor(self.tokens.correct_fg)
                    bg_col = QColor(self.tokens.bg_surface)
                    bw = 2.6
                else:
                    border_col = QColor(self.tokens.accent)
                    bg_col = QColor(self.tokens.bg_surface)
                    bw = 2.4

                p.setPen(QPen(border_col, bw))
                p.setBrush(bg_col)
                p.drawRoundedRect(rect, 18, 18)

                font_px = max(24, int(box_s * 0.48))
                f = QFont(self.font_family, 10, QFont.Bold if self.font_bold else QFont.DemiBold)
                f.setPixelSize(font_px)
                p.setFont(f)
                p.setPen(QColor(self.tokens.error_fg if self.engine.blocked_on_error else self.tokens.text_primary))
                p.drawText(rect, Qt.AlignCenter, disp_ch)

                # Explicit uppercase 'SHIFT' corner badge inside focal card when target is uppercase!
                if ch.isalpha() and ch.isupper():
                    tag_f = QFont("Segoe UI", 8, QFont.Bold)
                    tag_f.setPixelSize(max(9, int(box_s * 0.13)))
                    p.setFont(tag_f)
                    pill_r = QRectF(rect.left() + 8, rect.top() + 5, rect.width() - 16, max(14.0, box_s * 0.18))
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(self.tokens.accent))
                    p.drawRoundedRect(pill_r, 6, 6)
                    p.setPen(QColor("#FFFFFF"))
                    p.drawText(pill_r, Qt.AlignCenter, "SHIFT")
            else:
                dist = abs(rel)
                alpha = max(0.18, 0.82 - dist * 0.20) if rel > 0 else max(0.16, 0.56 - dist * 0.14)
                box_s = side_size * (0.94 if dist == 1 else 0.84)
                offset_dir = -1.0 if rel < 0 else 1.0
                base_shift = (focal_size * 0.56 + box_s * 0.56) + (dist - 1) * (box_s + 10.0)
                card_cx = cx + offset_dir * base_shift + self._slide_offset * step_x * 0.65
                rect = QRectF(card_cx - box_s / 2.0, cy - box_s / 2.0, box_s, box_s)
                if rect.right() < 8 or rect.left() > w - 8:
                    continue

                b_col = QColor(self.tokens.border)
                b_col.setAlphaF(alpha)
                bg_col = QColor(self.tokens.bg_elevated if rel > 0 else self.tokens.bg_surface)
                bg_col.setAlphaF(alpha * 0.9)
                p.setPen(QPen(b_col, 1.2))
                p.setBrush(bg_col)
                p.drawRoundedRect(rect, 10, 10)

                f = QFont(self.font_family, 10, QFont.Bold if self.font_bold else QFont.Medium)
                f.setPixelSize(max(16, int(box_s * 0.44)))
                p.setFont(f)
                if rel < 0 and idx < len(typed_buf):
                    fg = QColor(self.tokens.correct_fg if typed_buf[idx] == ch else self.tokens.error_fg)
                else:
                    fg = QColor(self.tokens.text_secondary)
                fg.setAlphaF(alpha)
                p.setPen(fg)
                p.drawText(rect, Qt.AlignCenter, disp_ch)


class GazeKeyDrillWidget(QFrame):
    """
    Complete Gaze-Fixed Key Drill container:
    - Fixed-center sliding character carousel (`_GazeCarouselCanvas`)
    - Localized finger instruction banner below center card (e.g. "왼손 검지로 [F] 키를 입력하세요.")
    - Ready/Done Space-bar hint label
    """

    def __init__(self, kb_engine: KeyboardEngine, i18n: I18nManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.kb = kb_engine
        self.i18n = i18n
        self.setObjectName("Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        self.canvas = _GazeCarouselCanvas(self)
        self.finger_prompt_lbl = QLabel("")
        self.finger_prompt_lbl.setAlignment(Qt.AlignCenter)
        self.finger_prompt_lbl.setWordWrap(True)
        self.finger_prompt_lbl.setStyleSheet("font-size: 16px; font-weight: bold; padding: 2px 8px;")

        self.sub_hint_lbl = QLabel("")
        self.sub_hint_lbl.setAlignment(Qt.AlignCenter)
        self.sub_hint_lbl.setWordWrap(True)
        self.sub_hint_lbl.setStyleSheet("font-size: 12px;")

        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.finger_prompt_lbl, 0)
        layout.addWidget(self.sub_hint_lbl, 0)

        self._physical_type: str = "ansi"
        self._waiting_manual_space: bool = False

    def bind_engine(self, engine: TypingEngine, physical_type: str = "ansi", animations: bool = True) -> None:
        self.canvas.engine = engine
        self.canvas.animations_enabled = animations
        self._physical_type = physical_type
        self._waiting_manual_space = False
        self.refresh_labels()
        self.canvas.update()

    def apply_theme(
        self,
        theme_code: str,
        animations: bool = True,
        physical_type: str = "ansi",
        font_family: str = "auto_mono",
        font_bold: bool = False,
    ) -> None:
        self.canvas.tokens = ThemeManager.get_tokens(theme_code)
        self.canvas.animations_enabled = animations
        self.canvas.font_family = resolve_typing_font_family(font_family)
        self.canvas.font_bold = bool(font_bold)
        self._physical_type = physical_type
        self.refresh_labels()
        self.canvas.update()

    def set_waiting_manual_space(self, waiting: bool) -> None:
        self._waiting_manual_space = waiting
        self.refresh_labels()

    def on_keystroke_result(self, is_correct: bool) -> None:
        self.canvas.trigger_advance(is_correct)
        self.refresh_labels()

    def refresh_labels(self) -> None:
        eng = self.canvas.engine
        t = self.i18n.t
        if not eng:
            self.finger_prompt_lbl.setText("")
            self.sub_hint_lbl.setText("")
            return

        if eng.is_completed:
            self.finger_prompt_lbl.setText("✓")
            self.sub_hint_lbl.setText(t("gaze_done_space"))
            return

        if self._waiting_manual_space:
            self.sub_hint_lbl.setText(t("gaze_manual_space_hint"))
        elif eng.started_ts is None:
            self.sub_hint_lbl.setText(t("gaze_ready_space"))
        else:
            self.sub_hint_lbl.setText("")

        ch = eng.current_expected_char
        if not ch:
            return
        req = self.kb.resolve_target_char(ch, self._physical_type)
        finger_code = req.finger if req else "OTHER"
        finger_name = t(f"finger_{finger_code}")
        has_mixed_case = any(c.isalpha() and c.isupper() for c in eng.target_text)
        if ch == " ":
            disp_key = "Space"
        elif has_mixed_case or (ch.isalpha() and ch.isupper()):
            disp_key = ch
        else:
            disp_key = tr_upper(ch) if ch.isalpha() else ch

        case_tag = ""
        if ch.isalpha() and ch.isupper():
            disp_key = f"Shift + {ch}"
            case_tag = f"  {t('gaze_case_upper_badge')}"
        elif ch.isalpha() and ch.islower() and (has_mixed_case or ch in ("o", "i", "ı", "c", "s", "u", "v", "w", "x", "z")):
            case_tag = f"  {t('gaze_case_lower_badge')}"
        elif req and req.need_shift:
            disp_key = f"Shift + {disp_key}"
        elif req and req.need_altgr:
            disp_key = f"AltGr + {req.base_char} → {ch}"

        self.finger_prompt_lbl.setText(f"{t('gaze_prompt_finger', finger=finger_name, key=disp_key)}{case_tag}")
