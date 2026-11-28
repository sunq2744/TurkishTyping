"""Offline Lucide-style linear vector icon generator using QPainter (zero external assets/network)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

_ICON_CACHE: Dict[Tuple[str, str, int], QIcon] = {}
_APP_ICON_CACHE: QIcon | None = None


def render_app_icon_pixmap(size: int = 256) -> QPixmap:
    """Render a crisp Linear-style keyboard app icon with highlighted Turkish 'Q' keycap."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)

    s = size / 256.0
    p.scale(s, s)

    # Squircle dark slate tile with subtle vertical sheen
    bg_rect = QRectF(12, 12, 232, 232)
    grad = QLinearGradient(12, 12, 12, 244)
    grad.setColorAt(0.0, QColor("#1E2028"))
    grad.setColorAt(1.0, QColor("#101114"))
    p.setPen(QPen(QColor("#36394A"), 4.0))
    p.setBrush(grad)
    p.drawRoundedRect(bg_rect, 52, 52)

    # Inner keyboard chassis
    kb_rect = QRectF(36, 56, 184, 144)
    p.setPen(QPen(QColor("#2E3140"), 3.0))
    p.setBrush(QColor("#17181C"))
    p.drawRoundedRect(kb_rect, 22, 22)

    # Row 1: 4 keycaps — first keycap highlighted in Linear Indigo (#818CF8) with crisp 'Q'
    key_y1 = 74
    key_w, key_h, gap = 36, 34, 8
    start_x = 48
    for i in range(4):
        kx = start_x + i * (key_w + gap)
        kr = QRectF(kx, key_y1, key_w, key_h)
        if i == 0:
            p.setPen(QPen(QColor("#A5B4FC"), 2.0))
            p.setBrush(QColor("#6366F1"))
            p.drawRoundedRect(kr, 8, 8)
            f = QFont("Segoe UI", 16, QFont.Bold)
            f.setPixelSize(21)
            p.setFont(f)
            p.setPen(QColor("#FFFFFF"))
            p.drawText(kr, Qt.AlignCenter, "Q")
        else:
            p.setPen(QPen(QColor("#343746"), 2.0))
            p.setBrush(QColor("#23252C"))
            p.drawRoundedRect(kr, 8, 8)

    # Row 2: 4 keycaps (with subtle emerald home-key accent on 3rd key)
    key_y2 = 116
    for i in range(4):
        kx = start_x + i * (key_w + gap)
        kr = QRectF(kx, key_y2, key_w, key_h)
        if i == 2:
            p.setPen(QPen(QColor("#4ADE80"), 2.0))
            p.setBrush(QColor("#1D2E27"))
        else:
            p.setPen(QPen(QColor("#343746"), 2.0))
            p.setBrush(QColor("#23252C"))
        p.drawRoundedRect(kr, 8, 8)

    # Row 3: Left mod + sleek Spacebar + Right mod
    key_y3 = 158
    p.setPen(QPen(QColor("#343746"), 2.0))
    p.setBrush(QColor("#23252C"))
    p.drawRoundedRect(QRectF(48, key_y3, 30, 26), 7, 7)
    p.setPen(QPen(QColor("#818CF8"), 2.2))
    p.setBrush(QColor("#242742"))
    p.drawRoundedRect(QRectF(86, key_y3, 84, 26), 7, 7)
    p.setPen(QPen(QColor("#343746"), 2.0))
    p.setBrush(QColor("#23252C"))
    p.drawRoundedRect(QRectF(178, key_y3, 30, 26), 7, 7)

    p.end()
    return pm


def get_app_icon() -> QIcon:
    """Return multi-resolution QIcon for window titlebar & OS taskbar (Windows/Linux/macOS)."""
    global _APP_ICON_CACHE
    if _APP_ICON_CACHE is not None:
        return _APP_ICON_CACHE
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_app_icon_pixmap(sz))
    _APP_ICON_CACHE = icon
    return icon


def export_app_icon_files(root_dir: Path) -> Tuple[Path, Path]:
    """Export app_icon.png (256px) and app_icon.ico (multi-size) to assets/icons/."""
    out_dir = root_dir / "assets" / "icons"
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "app_icon.png"
    ico_path = out_dir / "app_icon.ico"
    render_app_icon_pixmap(256).save(str(png_path), "PNG")
    # Save multi-size ICO using pure PNG-in-ICO container (supported natively by Windows Vista+/10/11 & Linux)
    import struct
    from PySide6.QtCore import QBuffer, QIODevice

    sizes = (16, 32, 48, 64, 128, 256)
    png_blobs = []
    for sz in sizes:
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        render_app_icon_pixmap(sz).save(buf, "PNG")
        png_blobs.append((sz, bytes(buf.data())))

    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    offset = 6 + 16 * len(png_blobs)
    entries = bytearray()
    body = bytearray()
    for sz, blob in png_blobs:
        dim = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset))
        body.extend(blob)
        offset += len(blob)
    ico_path.write_bytes(header + bytes(entries) + bytes(body))
    return png_path, ico_path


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
