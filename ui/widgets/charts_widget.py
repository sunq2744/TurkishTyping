"""Lightweight QPainter line & bar charts with dynamic i18n text & Light/Dark 2-theme support."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ui.themes.theme_manager import ThemeManager, ThemeTokens


class LineTrendChart(QWidget):
    """Minimal, readable dual-series growth chart (WPM & Accuracy) painted directly via QPainter."""

    def __init__(self, title: str = "", empty_text: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.title = title
        self.empty_text = empty_text
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.wpm_values: List[float] = []
        self.acc_values: List[float] = []
        self.acc_legend_label: str = "Accuracy(%)"
        self.setMinimumHeight(175)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def set_labels(self, title: str, empty_text: str, acc_label: str = "Accuracy(%)") -> None:
        self.title = title
        self.empty_text = empty_text
        self.acc_legend_label = acc_label
        self.update()

    def set_data(self, wpm_series: List[float], acc_series: List[float], theme_code: Optional[str] = None) -> None:
        self.wpm_values = list(wpm_series)
        self.acc_values = list(acc_series)
        if theme_code:
            self.tokens = ThemeManager.get_tokens(theme_code)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(QPen(QColor(self.tokens.border), 1))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(rect, self.tokens.radius_px, self.tokens.radius_px)

        p.setPen(QColor(self.tokens.text_primary))
        p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        p.drawText(QRectF(14, 8, max(80.0, self.width() - 190.0), 22), Qt.AlignLeft | Qt.AlignVCenter, self.title)

        plot = QRectF(44, 36, max(60.0, self.width() - 64.0), max(60.0, self.height() - 58.0))

        grid_pen = QPen(QColor(self.tokens.border), 1, Qt.DashLine)
        p.setFont(QFont("Segoe UI", 8))
        max_v = max([100.0, *self.wpm_values, *self.acc_values])

        for i in range(5):
            frac = i / 4.0
            y = plot.bottom() - frac * plot.height()
            p.setPen(grid_pen)
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            p.setPen(QColor(self.tokens.text_muted))
            p.drawText(QRectF(4, y - 8, 36, 16), Qt.AlignRight | Qt.AlignVCenter, f"{int(frac * max_v)}")

        if not self.wpm_values:
            p.setPen(QColor(self.tokens.text_muted))
            p.drawText(plot, Qt.AlignCenter | Qt.TextWordWrap, self.empty_text)
            return

        self._draw_series(p, plot, self.wpm_values, max_v, QColor(self.tokens.accent))
        if self.acc_values:
            self._draw_series(p, plot, self.acc_values, max_v, QColor(self.tokens.correct_fg))

        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.setPen(QColor(self.tokens.accent))
        p.drawText(QRectF(self.width() - 185, 8, 65, 20), Qt.AlignRight | Qt.AlignVCenter, "● WPM")
        p.setPen(QColor(self.tokens.correct_fg))
        p.drawText(QRectF(self.width() - 115, 8, 102, 20), Qt.AlignRight | Qt.AlignVCenter, f"● {self.acc_legend_label}")

    @staticmethod
    def _draw_series(p: QPainter, plot: QRectF, values: List[float], max_v: float, color: QColor) -> None:
        n = len(values)
        pts: List[QPointF] = []
        for idx, val in enumerate(values):
            x = plot.left() + (plot.width() * (idx / max(1, n - 1)) if n > 1 else plot.width() / 2.0)
            y = plot.bottom() - (max(0.0, min(max_v, val)) / max_v) * plot.height()
            pts.append(QPointF(x, y))

        if len(pts) >= 2:
            # Subtle translucent area fill under WPM/Accuracy curve (Linear analytical feel)
            area = QPainterPath(pts[0])
            for pt in pts[1:]:
                area.lineTo(pt)
            area.lineTo(QPointF(pts[-1].x(), plot.bottom()))
            area.lineTo(QPointF(pts[0].x(), plot.bottom()))
            area.closeSubpath()
            fill_col = QColor(color)
            fill_col.setAlphaF(0.10)
            p.setPen(Qt.NoPen)
            p.setBrush(fill_col)
            p.drawPath(area)

            path = QPainterPath(pts[0])
            for pt in pts[1:]:
                path.lineTo(pt)
            p.setPen(QPen(color, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

        p.setPen(Qt.NoPen)
        p.setBrush(color)
        for pt in pts:
            p.drawEllipse(pt, 2.8, 2.8)


class ConfusionBarChart(QWidget):
    """Horizontal bar chart visualizing top confused character pairs (e.g. ı -> i, ğ -> ü)."""

    def __init__(self, title: str = "", empty_text: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.title = title
        self.empty_text = empty_text
        self.unit_fmt: str = "{n}x"
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.items: List[Tuple[str, int]] = []
        self.setMinimumHeight(175)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def set_labels(self, title: str, empty_text: str, unit_fmt: str = "{n}x") -> None:
        self.title = title
        self.empty_text = empty_text
        self.unit_fmt = unit_fmt
        self.update()

    def set_items(self, items: List[Tuple[str, int]], theme_code: Optional[str] = None) -> None:
        self.items = items[:6]
        if theme_code:
            self.tokens = ThemeManager.get_tokens(theme_code)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(QPen(QColor(self.tokens.border), 1))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(rect, self.tokens.radius_px, self.tokens.radius_px)

        p.setPen(QColor(self.tokens.text_primary))
        p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        p.drawText(QRectF(14, 8, self.width() - 28, 22), Qt.AlignLeft | Qt.AlignVCenter, self.title)

        if not self.items:
            p.setPen(QColor(self.tokens.text_muted))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(rect.adjusted(12, 30, -12, -10), Qt.AlignCenter | Qt.TextWordWrap, self.empty_text)
            return

        max_cnt = max(1, max(cnt for _, cnt in self.items))
        y = 38.0
        row_h = min(22.0, (self.height() - 46.0) / max(1, len(self.items)))
        bar_max_w = max(50.0, self.width() - 165.0)

        p.setFont(QFont("Segoe UI", 9, QFont.Medium))
        for label, cnt in self.items:
            p.setPen(QColor(self.tokens.text_primary))
            p.drawText(QRectF(14, y, 78, row_h), Qt.AlignLeft | Qt.AlignVCenter, label)

            bw = (cnt / max_cnt) * bar_max_w
            bar_rect = QRectF(96, y + 3, bw, max(8.0, row_h - 6))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.tokens.error_fg))
            p.drawRoundedRect(bar_rect, 4, 4)

            p.setPen(QColor(self.tokens.text_secondary))
            cnt_txt = self.unit_fmt.format(n=cnt)
            p.drawText(QRectF(102 + bw, y, 56, row_h), Qt.AlignLeft | Qt.AlignVCenter, cnt_txt)
            y += row_h
