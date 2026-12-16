"""Gallery tile: one capture.

Every tile is the same width and the same height, and the picture inside it always has the
same 4:3 shape: the image is fitted and centre-cropped, never stretched, so a row of tiles
lines up whatever shape the original frames had. The reading itself (gender and age range)
is on the card as text, not only burned into the picture, so it can be read on screen and
by a screen reader.
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from ...constants import AGE_COLORS
from ...paths import images_dir
from ...types import LogEntry
from ..theme import theme
from .basics import Chip, gender_chip, make_label

THUMB_W, THUMB_H = 212, 159  # 4:3
CARD_W = THUMB_W + 20


class _Thumbnail(QWidget):
    """The picture at a fixed 4:3, scaled to cover and centre-cropped."""

    def __init__(self, path: str) -> None:
        super().__init__()
        self.setFixedSize(THUMB_W, THUMB_H)
        pixmap = QPixmap(path)
        self._pixmap = None if pixmap.isNull() else pixmap.scaled(
            THUMB_W * 2, THUMB_H * 2, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 5, 5)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), QColor(theme.palette.surface_alt))
        if self._pixmap is None:
            painter.setPen(QColor(theme.palette.muted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Image not found")
            return
        target, source = QRectF(self.rect()), QRectF(self._pixmap.rect())
        ratio = target.width() / target.height()
        if source.width() / source.height() > ratio:
            source.setWidth(source.height() * ratio)
        else:
            source.setHeight(source.width() / ratio)
        source.moveCenter(QRectF(self._pixmap.rect()).center())
        painter.drawPixmap(target, self._pixmap, source)


class ThumbCard(QFrame):
    """Click, Enter or Space opens the preview, so the grid is not mouse-only."""

    opened = Signal(int)

    def __init__(self, entry: LogEntry, index: int) -> None:
        super().__init__()
        self.setObjectName("thumb")
        self._index = index
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(CARD_W)
        stamp = entry.timestamp
        caption = f"{entry.gender}, age {entry.age}, {stamp:%d %B %Y} at {stamp:%I:%M %p}"
        self.setAccessibleName(caption)
        self.setAccessibleDescription("Press Enter to open the preview.")
        self.setToolTip(caption)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        layout.addWidget(_Thumbnail(str(images_dir() / entry.filename)))
        chips = QHBoxLayout()
        chips.setSpacing(5)
        chips.addWidget(gender_chip(entry.gender))
        chips.addWidget(Chip(entry.age, AGE_COLORS.get(entry.age, theme.palette.muted)))
        chips.addStretch()
        layout.addLayout(chips)
        when = make_label(f"{stamp:%d %b %Y}   {stamp:%I:%M %p}", "muted")
        when.setAccessibleName("Captured")
        layout.addWidget(when)
        self.setFixedHeight(self.sizeHint().height())  # every card the same height
