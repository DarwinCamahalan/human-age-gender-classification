"""Full-size preview of a captured image with its details. Arrow keys move between images, Esc closes."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ...constants import AGE_COLORS
from ...paths import images_dir
from ...types import LogEntry
from ..theme import theme
from .basics import Chip, gender_chip, make_label


class ImageDialog(QDialog):
    def __init__(self, entries: list[LogEntry], index: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Image Preview")
        self.setAccessibleName("Captured image preview")
        self.setModal(True)
        self._entries, self._index = entries, index
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 14)
        layout.setSpacing(12)
        self._image = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self._image.setMinimumSize(320, 240)
        self._image.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self._image.setWordWrap(True)
        self._image.setAccessibleName("Captured image")
        layout.addWidget(self._image, 1)
        info = QHBoxLayout()
        info.setSpacing(8)
        self._chips = QHBoxLayout()
        self._chips.setSpacing(6)
        info.addLayout(self._chips)
        self._caption = make_label("", "muted")
        info.addWidget(self._caption, 1)
        self._position = make_label("", "muted")
        info.addWidget(self._position)
        layout.addLayout(info)
        buttons = QHBoxLayout()
        self._prev, self._next = QPushButton("Previous"), QPushButton("Next")
        self._prev.setToolTip("Show the previous image (Left arrow)")
        self._next.setToolTip("Show the next image (Right arrow)")
        self._prev.setAccessibleName("Previous image")
        self._next.setAccessibleName("Next image")
        self._close = QPushButton("Close")
        self._close.setObjectName("primary")
        self._close.setToolTip("Close the preview (Escape)")
        self._close.setAccessibleName("Close the preview")
        self._close.setDefault(True)
        buttons.addWidget(self._prev)
        buttons.addWidget(self._next)
        buttons.addStretch()
        buttons.addWidget(self._close)
        layout.addLayout(buttons)
        self._prev.clicked.connect(lambda: self._step(-1))
        self._next.clicked.connect(lambda: self._step(1))
        self._close.clicked.connect(self.accept)
        QShortcut(QKeySequence(Qt.Key.Key_Left), self, lambda: self._step(-1))
        QShortcut(QKeySequence(Qt.Key.Key_Right), self, lambda: self._step(1))
        theme.changed.connect(self._apply_theme)
        self._apply_theme()
        self.resize(820, 680)
        self._show()

    def _apply_theme(self) -> None:
        self._prev.setIcon(theme.icon("chevron-left"))
        self._next.setIcon(theme.icon("chevron-right"))
        self._close.setIcon(theme.icon("x", color=theme.palette.ink_text))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._show()  # the label has an Ignored size policy, so this cannot grow the dialog

    def _step(self, delta: int) -> None:
        target = self._index + delta
        if 0 <= target < len(self._entries):
            self._index = target
            self._show()

    def _show(self) -> None:
        entry = self._entries[self._index]
        path = images_dir() / entry.filename
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self._image.setPixmap(QPixmap())
            self._image.setText(f"This image could not be opened. It may have been moved or deleted.\n{path.name}")
        else:
            room = self._image.size()
            self._image.setPixmap(pixmap.scaled(max(room.width(), 320), max(room.height(), 240),
                                                Qt.AspectRatioMode.KeepAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation))
            self._image.setText("")
        while self._chips.count():
            self._chips.takeAt(0).widget().deleteLater()
        self._chips.addWidget(gender_chip(entry.gender))
        self._chips.addWidget(Chip(f"Age {entry.age}", AGE_COLORS.get(entry.age, "#888888")))
        self._caption.setText(f"{entry.timestamp:%B %d, %Y  %I:%M %p}   {entry.filename}")
        self._position.setText(f"{self._index + 1} of {len(self._entries)}")
        self._image.setAccessibleDescription(f"{entry.gender}, age {entry.age}, {entry.timestamp:%d %B %Y %I:%M %p}")
        self._prev.setEnabled(self._index > 0)
        self._next.setEnabled(self._index < len(self._entries) - 1)
