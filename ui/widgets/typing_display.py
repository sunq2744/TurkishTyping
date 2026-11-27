"""Monkeytype-style minimal Turkish typing display with non-scored word/sentence meaning overlay."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.turkish_text import tr_lower
from core.typing_engine import TypingEngine
from ui.themes.theme_manager import ThemeManager, ThemeTokens, resolve_typing_font_family


class _PromptCanvas(QWidget):
    """Custom QPainter word-wrapped prompt renderer (always LTR for Turkish text)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMouseTracking(True)
        self.setMinimumHeight(138)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.engine: Optional[TypingEngine] = None
        self.font_family: str = resolve_typing_font_family("auto_mono")
        self.font_size: int = 22
        self.font_bold: bool = False
        self.meaning_mode: str = "en"          # 'off', 'en', 'ko', 'en_ko'
        self.meaning_position: str = "beside"  # 'off', 'beside', 'below', 'current_only', 'after_done', 'hover'
        self.meaning_font_size: int = 12
        self.meaning_opacity: int = 85
        self.word_meanings: Dict[str, Dict[str, str]] = {}
        self._word_boxes: List[Tuple[int, int, int, int, str]] = []

    def format_meaning(self, word: str) -> str:
        if self.meaning_mode == "off" or self.meaning_position == "off":
            return ""
        clean = word.strip(".,!?;:\"'()[]{}")
        m = self.word_meanings.get(clean) or self.word_meanings.get(tr_lower(clean))
        if not m:
            return ""
        en = m.get("en", "").strip()
        ko = m.get("ko", "").strip()
        if self.meaning_mode == "en":
            return en
        if self.meaning_mode == "ko":
            return ko
        if self.meaning_mode == "en_ko":
            parts = [p for p in (en, ko) if p]
            return " · ".join(parts)
        return ""

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        self._word_boxes.clear()

        if not self.engine or not self.engine.target_text:
            return

        target = self.engine.target_text
        cursor = self.engine.cursor
        typed_buf = self.engine.typed_buffer
        blocked_err = self.engine.blocked_on_error

        main_font = QFont(self.font_family, self.font_size, QFont.Bold if self.font_bold else QFont.Normal)
        gloss_font = QFont("Segoe UI", max(9, self.meaning_font_size))
        painter.setFont(main_font)
        fm = painter.fontMetrics()
        painter.setFont(gloss_font)
        gfm = painter.fontMetrics()

        margin_x = 20
        max_w = max(200, self.width() - margin_x * 2)
        line_h = fm.height() + (gfm.height() + 6 if self.meaning_position == "below" and self.meaning_mode != "off" else 14)

        # Split target into word spans `(start_idx, end_idx, word_str)`
        spans: List[Tuple[int, int, str]] = []
        idx = 0
        for tok in target.split(" "):
            spans.append((idx, idx + len(tok), tok))
            idx += len(tok) + 1

        # Determine current word span index so we can auto-scroll long texts smoothly
        cur_span_idx = 0
        for s_i, (s_start, s_end, _) in enumerate(spans):
            if s_start <= cursor <= s_end:
                cur_span_idx = s_i
                break

        # Layout lines
        lines: List[List[Tuple[int, int, str, str, int]]] = [[]]
        cur_x = 0
        space_w = fm.horizontalAdvance(" ") + 6
        span_line_map: Dict[int, int] = {}

        for s_i, (s_start, s_end, tok) in enumerate(spans):
            painter.setFont(main_font)
            tok_w = fm.horizontalAdvance(tok)
            gloss_txt = self.format_meaning(tok)
            extra_beside_w = 0
            if gloss_txt and self.meaning_position == "beside":
                painter.setFont(gloss_font)
                extra_beside_w = gfm.horizontalAdvance(f" ({gloss_txt})") + 4

            needed_w = tok_w + extra_beside_w
            if lines[-1] and (cur_x + needed_w > max_w):
                lines.append([])
                cur_x = 0

            span_line_map[s_i] = len(lines) - 1
            lines[-1].append((s_start, s_end, tok, gloss_txt, needed_w))
            cur_x += needed_w + space_w

        active_line = span_line_map.get(cur_span_idx, 0)
        visible_start_line = max(0, active_line - 1)
        max_visible_lines = max(2, (self.height() - 16) // max(1, line_h))

        y = 14 + fm.ascent()
        for l_idx in range(visible_start_line, min(len(lines), visible_start_line + max_visible_lines)):
            x = margin_x
            for s_start, s_end, tok, gloss_txt, _ in lines[l_idx]:
                word_start_x = x
                painter.setFont(main_font)

                # Subtle soft highlight behind the active word so the user's eye locks effortlessly
                is_active_word = s_start <= cursor <= s_end
                if is_active_word:
                    tok_w = fm.horizontalAdvance(tok)
                    w_bg = QColor(self.tokens.accent_soft)
                    w_bg.setAlphaF(0.45 if self.tokens.name == "light" else 0.35)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(w_bg)
                    painter.drawRoundedRect(QRectF(x - 4, y - fm.ascent() - 2, tok_w + 8, fm.height() + 4), 7, 7)

                for offset, ch in enumerate(tok):
                    c_idx = s_start + offset
                    cw = fm.horizontalAdvance(ch)

                    # High-contrast rounded pill for the EXACT character to type right now (impossible to miss!)
                    if c_idx == cursor:
                        pill_col = QColor(self.tokens.error_fg if blocked_err else self.tokens.accent)
                        painter.setPen(Qt.NoPen)
                        painter.setBrush(pill_col)
                        painter.drawRoundedRect(QRectF(x - 2, y - fm.ascent() - 1, cw + 4, fm.height() + 2), 6, 6)
                        fg = QColor("#FFFFFF")
                        cur_font = QFont(main_font)
                        cur_font.setWeight(QFont.Bold)
                        painter.setFont(cur_font)
                    elif c_idx < cursor:
                        painter.setFont(main_font)
                        typed_ch = typed_buf[c_idx] if c_idx < len(typed_buf) else ch
                        if typed_ch == ch:
                            fg = QColor("#1D9A4B" if self.tokens.name == "light" else "#34C759")
                        else:
                            painter.setPen(Qt.NoPen)
                            painter.setBrush(QColor(self.tokens.error_bg))
                            painter.drawRoundedRect(QRectF(x - 1, y - fm.ascent(), cw + 2, fm.height()), 4, 4)
                            fg = QColor(self.tokens.error_fg)
                    else:
                        painter.setFont(main_font)
                        # Crisp, clearly legible upcoming characters in both Light and Dark themes
                        fg = QColor("#2C2C2E" if self.tokens.name == "light" else "#E5E5EA")

                    painter.setPen(fg)
                    painter.drawText(x, y, ch)
                    x += cw
                painter.setFont(main_font)

                word_end_x = x
                self._word_boxes.append((word_start_x, y - fm.ascent(), word_end_x - word_start_x, fm.height(), gloss_txt))

                # Optional meaning rendering (strictly visual, never part of target_text!)
                show_this_gloss = False
                if gloss_txt and self.meaning_mode != "off":
                    if self.meaning_position in ("beside", "below"):
                        show_this_gloss = True
                    elif self.meaning_position == "current_only" and (s_start <= cursor <= s_end):
                        show_this_gloss = True
                    elif self.meaning_position == "after_done" and (cursor > s_end):
                        show_this_gloss = True

                if show_this_gloss:
                    painter.setFont(gloss_font)
                    g_col = QColor(self.tokens.text_muted)
                    g_col.setAlphaF(max(0.25, min(1.0, self.meaning_opacity / 100.0)))
                    painter.setPen(g_col)
                    if self.meaning_position == "beside":
                        g_str = f" ({gloss_txt})"
                        painter.drawText(x, y, g_str)
                        x += gfm.horizontalAdvance(g_str) + 4
                    else:
                        painter.drawText(word_start_x, y + gfm.height() + 2, gloss_txt)

                # Space character indicator at `s_end`
                painter.setFont(main_font)
                if s_end < len(target):
                    if cursor == s_end:
                        bg = QColor(self.tokens.error_bg if blocked_err else self.tokens.accent_soft)
                        painter.fillRect(x, y - fm.ascent() + 4, space_w - 2, fm.height() - 6, bg)
                    x += space_w

            y += line_h

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.meaning_position == "hover" and self.meaning_mode != "off":
            px, py = int(event.position().x()), int(event.position().y())
            tip = ""
            for bx, by, bw, bh, gloss in self._word_boxes:
                if bx <= px <= bx + bw and by <= py <= by + bh and gloss:
                    tip = gloss
                    break
            self.setToolTip(tip)
        else:
            self.setToolTip("")
        super().mouseMoveEvent(event)


class TypingDisplayWidget(QFrame):
    """Card wrapper combining _PromptCanvas and optional sentence-level translation banner."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setLayoutDirection(Qt.LeftToRight)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        self.canvas = _PromptCanvas(self)
        self.sentence_gloss_lbl = QLabel("")
        self.sentence_gloss_lbl.setWordWrap(True)
        self.sentence_gloss_lbl.setVisible(False)
        self.sentence_gloss_lbl.setStyleSheet("font-size: 13px; padding: 4px 16px;")

        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.sentence_gloss_lbl, 0)

        self._sentence_meanings: Dict[str, str] = {}
        self._sentence_mode: str = "off"

    def bind_engine(
        self,
        engine: TypingEngine,
        word_meanings: Optional[Dict[str, Dict[str, str]]] = None,
        sentence_meanings: Optional[Dict[str, str]] = None,
    ) -> None:
        self.canvas.engine = engine
        self.canvas.word_meanings = word_meanings or {}
        self._sentence_meanings = sentence_meanings or {}
        self._refresh_sentence_banner()
        self.canvas.update()

    def apply_preferences(
        self,
        theme_code: str,
        meaning_mode: str = "en",
        meaning_position: str = "beside",
        meaning_font_size: int = 13,
        meaning_opacity: int = 85,
        sentence_translation: str = "off",
        font_family: str = "auto_mono",
        font_size: int = 22,
        font_bold: bool = False,
    ) -> None:
        self.canvas.tokens = ThemeManager.get_tokens(theme_code)
        self.canvas.meaning_mode = meaning_mode
        self.canvas.meaning_position = meaning_position
        self.canvas.meaning_font_size = meaning_font_size
        self.canvas.meaning_opacity = meaning_opacity
        self.canvas.font_family = resolve_typing_font_family(font_family)
        self.canvas.font_size = font_size
        self.canvas.font_bold = bool(font_bold)
        self._sentence_mode = sentence_translation
        self._refresh_sentence_banner()
        self.canvas.update()

    def _refresh_sentence_banner(self) -> None:
        if not self._sentence_meanings or self._sentence_mode == "off":
            self.sentence_gloss_lbl.setVisible(False)
            return
        en = self._sentence_meanings.get("en", "")
        ko = self._sentence_meanings.get("ko", "")
        if self._sentence_mode == "en":
            txt = en
        elif self._sentence_mode == "ko":
            txt = ko
        else:
            txt = "  |  ".join(p for p in (en, ko) if p)
        self.sentence_gloss_lbl.setText(txt)
        self.sentence_gloss_lbl.setVisible(bool(txt))

    def refresh(self) -> None:
        self.canvas.update()
