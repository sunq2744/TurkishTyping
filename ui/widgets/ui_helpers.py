"""Responsive layout and anti-clipping widget helpers (FontMetrics-driven sizing & ScrollArea wrappers)."""

from __future__ import annotations

from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QFrame, QScrollArea, QSizePolicy, QWidget


def make_adaptive_combo(parent: Optional[QWidget] = None, min_chars: int = 10) -> QComboBox:
    """Create a QComboBox that never clips selected text or dropdown popup items across languages/DPI."""
    cb = QComboBox(parent)
    cb.setSizeAdjustPolicy(QComboBox.AdjustToContents)
    cb.setMinimumContentsLength(min_chars)
    cb.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
    return cb


def refresh_combo_popup_width(cb: QComboBox) -> None:
    """Dynamically expand QComboBox popup view width using QFontMetrics so long translations never truncate."""
    if cb.count() == 0:
        return
    fm = cb.fontMetrics()
    max_px = max(fm.horizontalAdvance(cb.itemText(i)) for i in range(cb.count()))
    view = cb.view()
    if view is not None:
        view.setMinimumWidth(max(cb.width(), max_px + 48))


def wrap_in_scroll_area(content: QWidget, parent: Optional[QWidget] = None) -> QScrollArea:
    """Wrap a screen widget inside a borderless responsive QScrollArea so low resolutions never clip controls."""
    content.setObjectName("ScrollContent")
    area = QScrollArea(parent)
    area.setFrameShape(QFrame.NoFrame)
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    area.setWidget(content)
    return area
