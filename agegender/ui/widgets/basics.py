"""Small reusable widgets: cards, chips, the segmented switch and the empty state."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from ...constants import GENDER_COLORS
from ..colour import readable
from ..iconset import icon as make_icon
from ..theme import theme


def make_label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    label = QLabel(text)
    if name:
        label.setObjectName(name)
    label.setWordWrap(wrap)
    return label


class Card(QFrame):
    """White (or dark) panel with a hairline border. Content goes in `.body`."""

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 16)
        outer.setSpacing(10)
        if title:
            heading = make_label(title, "cardTitle", wrap=True)
            self.setAccessibleName(title)
            outer.addWidget(heading)
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        self.body.setAlignment(Qt.AlignmentFlag.AlignTop)
        outer.addLayout(self.body, 1)


class Chip(QWidget):
    """Compact coloured label, e.g. 'Satisfied'.

    The fill keeps the original chart colour; the ring around the dot is the same hue
    shaded until it reaches 3:1 against the card, so the mark is identifiable.
    """

    def __init__(self, text: str, color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text, self._color = text, color
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(text)
        self.setToolTip(text)
        theme.changed.connect(self.update)
        self.update_geometry()

    def set_text(self, text: str) -> None:
        self._text = text
        self.setAccessibleName(text)
        self.setToolTip(text)
        self.update_geometry()
        self.update()

    def update_geometry(self) -> None:
        metrics = QFontMetrics(self.font())
        self.setFixedSize(metrics.horizontalAdvance(self._text) + 36, metrics.height() + 8)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        surface = theme.palette.surface
        color = QColor(self._color)
        edge = QColor(readable(self._color, surface, 3.0))
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color.red(), color.green(), color.blue(), 38))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QPen(edge, 1))
        painter.setBrush(color)
        painter.drawEllipse(QRectF(8, self.height() / 2 - 3.5, 7, 7))
        painter.setPen(QColor(theme.palette.text))
        painter.drawText(self.rect().adjusted(22, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter, self._text)


def gender_chip(gender: str, confidence: float | None = None) -> Chip:
    text = gender if confidence is None else f"{gender}  {confidence:.0%}"
    return Chip(text, GENDER_COLORS.get(gender, "#888888"))


class Segmented(QWidget):
    """Two or more mutually exclusive buttons joined together (e.g. By Month | By Week)."""

    changed = Signal(str)

    def __init__(self, options: list[str], name: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(name or "View")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._group = QButtonGroup(self)
        for i, option in enumerate(options):
            button = QPushButton(option)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setObjectName("segmentFirst" if i == 0 else "segmentLast" if i == len(options) - 1 else "segment")
            button.setToolTip(f"Show {option.lower()}")
            button.setAccessibleName(option)
            self._group.addButton(button)
            layout.addWidget(button)
            button.clicked.connect(lambda _=False, o=option: self.changed.emit(o))
        self._group.buttons()[0].setChecked(True)

    def value(self) -> str:
        return self._group.checkedButton().text()

    def choose(self, option: str) -> None:
        """Select an option from code, as a click would."""
        for button in self._group.buttons():
            if button.text() == option:
                button.click()
                return


class EmptyState(QFrame):
    """Message shown instead of a blank screen when there is nothing to display yet."""

    def __init__(self, title: str, hint: str, glyph: str = "inbox", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("empty")
        self._glyph = glyph
        self.setAccessibleName(title)
        self.setAccessibleDescription(hint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 40, 24, 40)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._mark = QLabel()
        self._mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._mark.setAccessibleName("")
        layout.addWidget(self._mark)
        self._heading = make_label(title, "cardTitle", wrap=True)
        self._hint = make_label(hint, "muted", wrap=True)
        for label in (self._heading, self._hint):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)
        theme.changed.connect(self._apply_theme)
        self._apply_theme()

    def set_text(self, title: str, hint: str) -> None:
        """Say why the screen is empty: nothing saved yet, or nothing matching the filters."""
        self._heading.setText(title)
        self._hint.setText(hint)
        self.setAccessibleName(title)
        self.setAccessibleDescription(hint)

    def _apply_theme(self) -> None:
        self._mark.setPixmap(make_icon(self._glyph, theme.palette.muted).pixmap(30, 30))
