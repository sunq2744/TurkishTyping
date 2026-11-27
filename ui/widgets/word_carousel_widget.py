"""Gaze-Centered One-Word-at-a-Time Carousel Widget with Smooth Caret & Upcoming Word Preview."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.turkish_text import tr_lower
from core.typing_engine import TypingEngine
from ui.themes.theme_manager import (
    ANIM_CARET_MS,
    ANIM_WORD_SLIDE_MS,
    ThemeManager,
    ThemeTokens,
    resolve_mono_font_family,
    resolve_typing_font_family,
)


class _WordCarouselCanvas(QWidget):
    """
    Linear-grade centered one-word carousel:
    - Strictly centered focal word in crisp monospace font
    - Smooth animated caret pill (`100ms OutCubic`, non-queuing) gliding across characters
    - Upcoming 2-3 word previews sliding smoothly from right (`185ms OutCubic`)
    - Previous completed word smoothly sliding left and fading out
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMinimumHeight(148)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.engine: Optional[TypingEngine] = None
        self.font_family: str = resolve_mono_font_family()
        self.font_size: int = 24
        self.font_bold: bool = False
        self.animations_enabled: bool = True

        self._word_spans: List[Tuple[int, int, str]] = []
        self._last_word_idx: int = 0
        self._word_slide: float = 0.0
        self._word_anim = QVariantAnimation(self)
        self._word_anim.setDuration(ANIM_WORD_SLIDE_MS)
        self._word_anim.setStartValue(1.0)
        self._word_anim.setEndValue(0.0)
        self._word_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._word_anim.valueChanged.connect(self._on_word_slide)

        # Smooth Caret horizontal interpolation (non-queuing fluid glide)
        self._caret_x: float = -1.0
        self._caret_w: float = 20.0
        self._caret_target_x: float = -1.0
        self._caret_anim = QVariantAnimation(self)
        self._caret_anim.setDuration(ANIM_CARET_MS)
        self._caret_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._caret_anim.valueChanged.connect(self._on_caret_step)

    def _on_word_slide(self, val: object) -> None:
        self._word_slide = float(val)
        self.update()

    def _on_caret_step(self, val: object) -> None:
        self._caret_x = float(val)
        self.update()

    def bind_engine(self, engine: TypingEngine) -> None:
        self.engine = engine
        self._word_spans.clear()
        idx = 0
        for tok in engine.target_text.split(" "):
            self._word_spans.append((idx, idx + len(tok), tok))
            idx += len(tok) + 1
        self._last_word_idx = 0
        self._word_slide = 0.0
        self._caret_x = -1.0
        self._caret_target_x = -1.0
        self.update()

    def current_word_index(self) -> int:
        if not self.engine or not self._word_spans:
            return 0
        cur = self.engine.cursor
        for i, (s, e, _) in enumerate(self._word_spans):
            if s <= cur <= e:
                return i
        return len(self._word_spans) - 1

    def current_word_text(self) -> str:
        if not self._word_spans:
            return ""
        return self._word_spans[self.current_word_index()][2]

    def notify_progress(self) -> None:
        w_idx = self.current_word_index()
        if w_idx != self._last_word_idx:
            self._last_word_idx = w_idx
            self._caret_x = -1.0
            self._caret_target_x = -1.0
            if self.animations_enabled:
                self._word_anim.stop()
                self._word_slide = 1.0
                self._word_anim.start()
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self.engine or not self._word_spans:
            return

        w = float(self.width())
        h = float(self.height())
        cx = w * 0.50  # Strictly centered active word (Linear minimal focus)
        cy = h * 0.50

        w_idx = self.current_word_index()
        cur_start, cur_end, cur_tok = self._word_spans[w_idx]
        cursor = self.engine.cursor
        typed_buf = self.engine.typed_buffer
        blocked_err = self.engine.blocked_on_error

        focal_weight = QFont.Bold if self.font_bold else QFont.Medium
        side_weight = QFont.DemiBold if self.font_bold else QFont.Normal
        focal_font = QFont(self.font_family, max(20, min(32, self.font_size + 2)), focal_weight)
        side_font = QFont(self.font_family, max(13, min(18, self.font_size - 5)), side_weight)
        p.setFont(focal_font)
        fm = p.fontMetrics()

        tok_w = float(fm.horizontalAdvance(cur_tok))
        card_w = max(144.0, tok_w + 56.0)
        card_h = max(72.0, float(fm.height()) + 30.0)
        slide_px = self._word_slide * 64.0
        focal_rect = QRectF(cx - card_w / 2.0 + slide_px, cy - card_h / 2.0, card_w, card_h)

        # Previous completed word sliding left and fading out smoothly
        if w_idx > 0:
            prev_s, prev_e, prev_tok = self._word_spans[w_idx - 1]
            p.setFont(side_font)
            sfm = p.fontMetrics()
            pw = max(72.0, float(sfm.horizontalAdvance(prev_tok)) + 28.0)
            ph = card_h * 0.70
            pr = QRectF(focal_rect.left() - 18.0 - pw, cy - ph / 2.0, pw, ph)
            if pr.right() > 10:
                prev_alpha = max(0.25, 0.55 - (1.0 - self._word_slide) * 0.12)
                bg = QColor(self.tokens.bg_elevated)
                bg.setAlphaF(prev_alpha)
                bd = QColor(self.tokens.border)
                bd.setAlphaF(prev_alpha)
                p.setPen(QPen(bd, 1.0))
                p.setBrush(bg)
                p.drawRoundedRect(pr, 8, 8)
                fg = QColor(self.tokens.correct_fg)
                fg.setAlphaF(prev_alpha + 0.15)
                p.setPen(fg)
                p.drawText(pr, Qt.AlignCenter, prev_tok)

        # Upcoming 3 preview words sliding smoothly from the right
        right_cursor = focal_rect.right() + 18.0
        for step in (1, 2, 3):
            ni = w_idx + step
            if ni >= len(self._word_spans):
                break
            _, _, ntok = self._word_spans[ni]
            p.setFont(side_font)
            sfm = p.fontMetrics()
            nw = max(76.0, float(sfm.horizontalAdvance(ntok)) + 30.0)
            nh = card_h * (0.74 if step == 1 else 0.66)
            nr = QRectF(right_cursor, cy - nh / 2.0, nw, nh)
            if nr.left() > w - 12:
                break
            alpha = max(0.22, 0.80 - (step - 1) * 0.26)
            bg = QColor(self.tokens.bg_elevated)
            bg.setAlphaF(alpha)
            bd = QColor(self.tokens.border)
            bd.setAlphaF(alpha)
            p.setPen(QPen(bd, 1.0))
            p.setBrush(bg)
            p.drawRoundedRect(nr, 8, 8)
            fg = QColor(self.tokens.text_secondary)
            fg.setAlphaF(alpha)
            p.setPen(fg)
            p.drawText(nr, Qt.AlignCenter, ntok)
            right_cursor = nr.right() + 14.0

        # Crisp Linear Focal Card (no heavy drop shadow, clean 1.6px border)
        b_col = QColor(self.tokens.error_fg if blocked_err else self.tokens.accent)
        p.setPen(QPen(b_col, 1.8))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(focal_rect, 10, 10)

        # Measure each char in focal word & compute Smooth Caret position
        p.setFont(focal_font)
        text_x = focal_rect.center().x() - tok_w / 2.0
        baseline_y = focal_rect.center().y() + (fm.ascent() - fm.descent()) / 2.0

        char_positions: List[Tuple[int, str, float, float]] = []
        run_x = text_x
        target_caret_x = run_x
        target_caret_w = 18.0
        at_space = cursor == cur_end and cur_end < len(self.engine.target_text)
        for off, ch in enumerate(cur_tok):
            c_idx = cur_start + off
            cw = float(fm.horizontalAdvance(ch))
            char_positions.append((c_idx, ch, run_x, cw))
            if c_idx == cursor:
                target_caret_x = run_x
                target_caret_w = cw
            run_x += cw
        if at_space:
            target_caret_x = run_x + 6.0
            target_caret_w = 18.0
            # Place space pill cleanly to the right of the completed word without overlapping the last letter
            self._caret_anim.stop()
            self._caret_x = target_caret_x
            self._caret_target_x = target_caret_x
        elif self._caret_x < 0.0 or not self.animations_enabled:
            self._caret_x = target_caret_x
            self._caret_target_x = target_caret_x
        elif abs(target_caret_x - self._caret_target_x) > 0.5:
            self._caret_anim.stop()
            self._caret_anim.setStartValue(self._caret_x)
            self._caret_anim.setEndValue(target_caret_x)
            self._caret_target_x = target_caret_x
            self._caret_anim.start()
        self._caret_w = target_caret_w

        # Draw Smooth Caret rounded pill behind active char (or Space indicator)
        pill_col = QColor(self.tokens.error_fg if blocked_err else self.tokens.accent)
        p.setPen(Qt.NoPen)
        p.setBrush(pill_col)
        p.drawRoundedRect(
            QRectF(self._caret_x - 2.5, baseline_y - fm.ascent() - 1.0, self._caret_w + 5.0, float(fm.height()) + 2.0),
            7.0,
            7.0,
        )

        # Draw word characters crisply on top of smooth caret
        for c_idx, ch, cx_pos, _cw in char_positions:
            if c_idx == cursor:
                fg = QColor("#FFFFFF")
            elif c_idx < cursor:
                typed_ch = typed_buf[c_idx] if c_idx < len(typed_buf) else ch
                fg = QColor("#1D9A4B" if self.tokens.name == "light" else "#34C759") if typed_ch == ch else QColor(self.tokens.error_fg)
            else:
                fg = QColor("#2C2C2E" if self.tokens.name == "light" else "#E5E5EA")
            p.setPen(fg)
            p.drawText(int(cx_pos), int(baseline_y), ch)

        if at_space:
            p.setPen(QColor("#FFFFFF"))
            p.drawText(int(self._caret_x + 2.0), int(baseline_y), "␣")


class WordCarouselWidget(QFrame):
    """Complete One-Word-at-a-Time Gaze-Centered Word Widget with integrated word meaning banner."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setLayoutDirection(Qt.LeftToRight)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        self.canvas = _WordCarouselCanvas(self)
        self.meaning_lbl = QLabel("")
        self.meaning_lbl.setAlignment(Qt.AlignCenter)
        self.meaning_lbl.setWordWrap(True)
        self.meaning_lbl.setStyleSheet("font-size: 14px; font-weight: 600;")

        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.meaning_lbl, 0)

        self.word_meanings: Dict[str, Dict[str, str]] = {}
        self.meaning_mode: str = "en"

    def bind_engine(self, engine: TypingEngine, word_meanings: Optional[Dict[str, Dict[str, str]]] = None) -> None:
        self.word_meanings = word_meanings or {}
        self.canvas.bind_engine(engine)
        self._update_meaning()

    def apply_preferences(
        self,
        theme_code: str,
        meaning_mode: str = "en",
        font_family: str = "auto_mono",
        font_size: int = 24,
        font_bold: bool = False,
        animations: bool = True,
    ) -> None:
        self.canvas.tokens = ThemeManager.get_tokens(theme_code)
        self.canvas.font_family = resolve_typing_font_family(font_family)
        self.canvas.font_size = font_size
        self.canvas.font_bold = bool(font_bold)
        self.canvas.animations_enabled = animations
        self.meaning_mode = meaning_mode
        self._update_meaning()
        self.canvas.update()

    def _update_meaning(self) -> None:
        if self.meaning_mode == "off":
            self.meaning_lbl.setText("")
            return
        w = self.canvas.current_word_text().strip(".,!?;:\"'()[]{}")
        m = self.word_meanings.get(w) or self.word_meanings.get(tr_lower(w))
        if not m:
            self.meaning_lbl.setText("")
            return
        en = m.get("en", "").strip()
        ko = m.get("ko", "").strip()
        if self.meaning_mode == "en":
            txt = en
        elif self.meaning_mode == "ko":
            txt = ko
        else:
            txt = "  ·  ".join(p for p in (en, ko) if p)
        self.meaning_lbl.setText(txt)

    def refresh(self) -> None:
        self.canvas.notify_progress()
        self._update_meaning()
