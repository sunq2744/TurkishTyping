"""Lightweight QPainter line & bar charts (zero PyQtGraph / NumPy dependency, full 3-theme support)."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ui.themes.theme_manager import ThemeManager, ThemeTokens


class LineTrendChart(QWidget):
    """Minimal, readable dual-series growth chart (WPM & Accuracy) painted directly via QPainter."""

    def __init__(self, title: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.title = title
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.wpm_values: List[float] = []
        self.acc_values: List[float] = []
        self.setMinimumHeight(175)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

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
        p.drawText(QRectF(14, 8, self.width() - 28, 22), Qt.AlignLeft | Qt.AlignVCenter, self.title)

        plot = QRectF(42, 36, max(60.0, self.width() - 62.0), max(60.0, self.height() - 58.0))

        # Grid lines
        grid_pen = QPen(QColor(self.tokens.border), 1, Qt.DashLine)
        p.setFont(QFont("Segoe UI", 8))
        max_v = max([100.0, *self.wpm_values, *self.acc_values])

        for i in range(5):
            frac = i / 4.0
            y = plot.bottom() - frac * plot.height()
            p.setPen(grid_pen)
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            p.setPen(QColor(self.tokens.text_muted))
            p.drawText(QRectF(4, y - 8, 34, 16), Qt.AlignRight | Qt.AlignVCenter, f"{int(frac * max_v)}")

        if not self.wpm_values:
            p.setPen(QColor(self.tokens.text_muted))
            p.drawText(plot, Qt.AlignCenter, "연습 세션이 누적되면 성장 추이 그래프가 표시됩니다.")
            return

        self._draw_series(p, plot, self.wpm_values, max_v, QColor(self.tokens.accent))
        if self.acc_values:
            self._draw_series(p, plot, self.acc_values, max_v, QColor(self.tokens.correct_fg))

        # Legend in top-right
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.setPen(QColor(self.tokens.accent))
        p.drawText(QRectF(self.width() - 180, 8, 80, 20), Qt.AlignRight | Qt.AlignVCenter, "● WPM")
        p.setPen(QColor(self.tokens.correct_fg))
        p.drawText(QRectF(self.width() - 92, 8, 78, 20), Qt.AlignRight | Qt.AlignVCenter, "● 정확도(%)")

    @staticmethod
    def _draw_series(p: QPainter, plot: QRectF, values: List[float], max_v: float, color: QColor) -> None:
        n = len(values)
        pts: List[QPointF] = []
        for idx, val in enumerate(values):
            x = plot.left() + (plot.width() * (idx / max(1, n - 1)) if n > 1 else plot.width() / 2.0)
            y = plot.bottom() - (max(0.0, min(max_v, val)) / max_v) * plot.height()
            pts.append(QPointF(x, y))

        if len(pts) >= 2:
            path = QPainterPath(pts[0])
            for pt in pts[1:]:
                path.lineTo(pt)
            p.setPen(QPen(color, 2.3))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

        p.setPen(Qt.NoPen)
        p.setBrush(color)
        for pt in pts:
            p.drawEllipse(pt, 3.2, 3.2)


class ConfusionBarChart(QWidget):
    """Horizontal bar chart visualizing top confused character pairs (e.g. ı -> i, ğ -> ü)."""

    def __init__(self, title: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.title = title
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.items: List[Tuple[str, int]] = []
        self.setMinimumHeight(175)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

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
            p.drawText(rect.adjusted(10, 30, -10, -10), Qt.AlignCenter, "아직 기록된 혼동 문자 쌍이 없습니다.")
            return

        max_cnt = max(1, max(cnt for _, cnt in self.items))
        y = 38.0
        row_h = min(22.0, (self.height() - 46.0) / max(1, len(self.items)))
        bar_max_w = max(60.0, self.width() - 150.0)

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
            p.drawText(QRectF(102 + bw, y, 42, row_h), Qt.AlignLeft | Qt.AlignVCenter, f"{cnt}회")
            y += row_h
