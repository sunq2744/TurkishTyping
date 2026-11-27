"""Offline Lucide-style linear vector icon generator using QPainter (zero external assets/network)."""

from __future__ import annotations

from typing import Dict, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_ICON_CACHE: Dict[Tuple[str, str, int], QIcon] = {}


def get_lucide_icon(name: str, color_hex: str, size: int = 18) -> QIcon:
    """Return a cached crisp 1.6px-stroke Lucide-style linear QIcon."""
    key = (name, color_hex.lower(), size)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached

    dpr = 2
    px = size * dpr
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(QColor(color_hex), 1.65, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    # Coordinate space normalized to 24x24 Lucide grid
    s = size / 24.0
    p.scale(s, s)

    if name == "home":
        path = QPainterPath()
        path.moveTo(3, 10.5)
        path.lineTo(12, 3.2)
        path.lineTo(21, 10.5)
        p.drawPath(path)
        path2 = QPainterPath()
        path2.moveTo(5.5, 9.5)
        path2.lineTo(5.5, 20)
        path2.lineTo(18.5, 20)
        path2.lineTo(18.5, 9.5)
        p.drawPath(path2)
        p.drawLine(QPointF(9.8, 20), QPointF(9.8, 14))
        p.drawLine(QPointF(14.2, 20), QPointF(14.2, 14))
        p.drawLine(QPointF(9.8, 14), QPointF(14.2, 14))
    elif name == "curriculum":
        # Layers / structured path icon
        p.drawRoundedRect(QRectF(3.5, 4.5, 17, 4.5), 1.5, 1.5)
        p.drawRoundedRect(QRectF(3.5, 11.0, 17, 4.5), 1.5, 1.5)
        p.drawLine(QPointF(5.5, 19.2), QPointF(18.5, 19.2))
    elif name == "free":
        # Keyboard outline
        p.drawRoundedRect(QRectF(2.5, 5.5, 19, 13), 2.5, 2.5)
        for x in (6, 9.5, 13, 16.5):
            p.drawLine(QPointF(x, 9.5), QPointF(x + 1.2, 9.5))
            p.drawLine(QPointF(x, 12.5), QPointF(x + 1.2, 12.5))
        p.drawLine(QPointF(7.5, 15.5), QPointF(16.5, 15.5))
    elif name == "proverbs":
        # Book-open / quote icon
        p.drawRoundedRect(QRectF(3.5, 4.0, 8.5, 16.0), 1.6, 1.6)
        p.drawRoundedRect(QRectF(12.0, 4.0, 8.5, 16.0), 1.6, 1.6)
        p.drawLine(QPointF(6.0, 8.5), QPointF(9.5, 8.5))
        p.drawLine(QPointF(6.0, 12.0), QPointF(9.5, 12.0))
        p.drawLine(QPointF(14.5, 8.5), QPointF(18.0, 8.5))
        p.drawLine(QPointF(14.5, 12.0), QPointF(18.0, 12.0))
    elif name == "games":
        # Gamepad
        p.drawRoundedRect(QRectF(2.5, 6.5, 19, 11), 4.5, 4.5)
        p.drawLine(QPointF(6.5, 12), QPointF(10.5, 12))
        p.drawLine(QPointF(8.5, 10), QPointF(8.5, 14))
        p.drawEllipse(QPointF(15.2, 11.0), 0.7, 0.7)
        p.drawEllipse(QPointF(17.5, 13.0), 0.7, 0.7)
    elif name == "test":
        # Gauge / Timer
        p.drawEllipse(QPointF(12, 13), 7.5, 7.5)
        p.drawLine(QPointF(12, 13), QPointF(15.8, 9.8))
        p.drawLine(QPointF(9.5, 3.2), QPointF(14.5, 3.2))
        p.drawLine(QPointF(12, 3.2), QPointF(12, 5.5))
    elif name == "analytics":
        # Bar chart
        p.drawLine(QPointF(4, 19.5), QPointF(20, 19.5))
        p.drawRoundedRect(QRectF(5.5, 12.5, 3.0, 7.0), 0.8, 0.8)
        p.drawRoundedRect(QRectF(10.5, 8.0, 3.0, 11.5), 0.8, 0.8)
        p.drawRoundedRect(QRectF(15.5, 5.0, 3.0, 14.5), 0.8, 0.8)
    elif name == "wordbook":
        # Bookmark / list
        path = QPainterPath()
        path.moveTo(6, 4)
        path.lineTo(18, 4)
        path.lineTo(18, 20)
        path.lineTo(12, 15.8)
        path.lineTo(6, 20)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "settings":
        # Sliders / Gear simplified
        p.drawEllipse(QPointF(12, 12), 3.2, 3.2)
        p.drawEllipse(QPointF(12, 12), 7.4, 7.4)
        for dx, dy in ((0, -9.2), (0, 9.2), (-9.2, 0), (9.2, 0)):
            p.drawLine(QPointF(12 + dx * 0.8, 12 + dy * 0.8), QPointF(12 + dx, 12 + dy))
    elif name == "sound_on":
        path = QPainterPath()
        path.moveTo(4, 9.5)
        path.lineTo(8, 9.5)
        path.lineTo(13, 5.5)
        path.lineTo(13, 18.5)
        path.lineTo(8, 14.5)
        path.lineTo(4, 14.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawArc(QRectF(14.5, 8.0, 4.5, 8.0), -60 * 16, 120 * 16)
        p.drawArc(QRectF(15.5, 5.5, 6.5, 13.0), -60 * 16, 120 * 16)
    elif name == "sound_off":
        path = QPainterPath()
        path.moveTo(4, 9.5)
        path.lineTo(8, 9.5)
        path.lineTo(13, 5.5)
        path.lineTo(13, 18.5)
        path.lineTo(8, 14.5)
        path.lineTo(4, 14.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(16, 9.5), QPointF(20.5, 14.5))
        p.drawLine(QPointF(20.5, 9.5), QPointF(16, 14.5))
    elif name == "user":
        p.drawEllipse(QPointF(12, 8.2), 3.6, 3.6)
        p.drawArc(QRectF(5.0, 14.0, 14.0, 11.0), 20 * 16, 140 * 16)
    elif name == "sidebar_toggle":
        p.drawRoundedRect(QRectF(3.5, 4.5, 17, 15), 2.5, 2.5)
        p.drawLine(QPointF(9.2, 4.5), QPointF(9.2, 19.5))
    elif name == "focus_mode":
        # Expand / focus corners
        p.drawLine(QPointF(4, 9), QPointF(4, 4))
        p.drawLine(QPointF(4, 4), QPointF(9, 4))
        p.drawLine(QPointF(20, 9), QPointF(20, 4))
        p.drawLine(QPointF(20, 4), QPointF(15, 4))
        p.drawLine(QPointF(4, 15), QPointF(4, 20))
        p.drawLine(QPointF(4, 20), QPointF(9, 20))
        p.drawLine(QPointF(20, 15), QPointF(20, 20))
        p.drawLine(QPointF(20, 20), QPointF(15, 20))
    elif name == "theme_dark":
        # Moon crescent
        path = QPainterPath()
        path.addEllipse(QRectF(5, 5, 14, 14))
        cut = QPainterPath()
        cut.addEllipse(QRectF(10, 3.5, 12, 12))
        p.drawPath(path.subtracted(cut))
    elif name == "theme_light":
        # Sun
        p.drawEllipse(QPointF(12, 12), 4.0, 4.0)
        for dx, dy in ((0, -8.5), (0, 8.5), (-8.5, 0), (8.5, 0), (-6, -6), (6, 6), (-6, 6), (6, -6)):
            p.drawLine(QPointF(12 + dx * 0.72, 12 + dy * 0.72), QPointF(12 + dx, 12 + dy))
    else:
        p.drawEllipse(QPointF(12, 12), 6, 6)

    p.end()
    icon = QIcon(pm)
    _ICON_CACHE[key] = icon
    return icon
