"""Black navigation sidebar with the four original sections and a theme switch.

Every control carries an icon from the one vector set, an accessible name and a tooltip,
and can be reached and operated from the keyboard alone.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QPushButton, QVBoxLayout

from ..theme import theme
from .basics import make_label

# (label, icon name, what the section shows)
SECTIONS = (
    ("Realtime Video", "video", "The live camera with age and gender on every face"),
    ("Captured Images", "images", "Pictures saved from the camera"),
    ("Graphs", "chart-pie", "Age and gender shares of everything captured"),
    ("Logs", "table-2", "Every capture as a searchable table"),
)


class Sidebar(QFrame):
    selected = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("sidebar")
        self._compact = False
        self._full_width = 232
        self.setFixedWidth(self._full_width)
        self.setAccessibleName("Main navigation")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 22, 14, 16)
        layout.setSpacing(4)
        self._brand = make_label("Human Age & Gender Classification", "brand", wrap=True)
        self._brand_sub = make_label("For CCTV cameras in shopping malls", "brandSub", wrap=True)
        layout.addWidget(self._brand)
        layout.addWidget(self._brand_sub)
        layout.addSpacing(26)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: list[QPushButton] = []
        for index, (name, _icon, hint) in enumerate(SECTIONS):
            button = QPushButton(name)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(hint)
            button.setAccessibleName(name)
            button.setAccessibleDescription(hint)
            self._group.addButton(button, index)
            self._buttons.append(button)
            layout.addWidget(button)
        self._group.idClicked.connect(self.selected)
        layout.addStretch()
        self._toggle = QPushButton()
        self._toggle.setObjectName("themeToggle")
        self._toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle.clicked.connect(theme.toggle)
        layout.addWidget(self._toggle)
        theme.changed.connect(self._apply_theme)
        self._apply_theme()

    def _apply_theme(self) -> None:
        """Re-tint every icon for the new palette and update the switch wording."""
        for button, (_name, name, _hint) in zip(self._buttons, SECTIONS):
            button.setIcon(theme.sidebar_icon(name))
        wording = "Switch to light theme" if theme.is_dark else "Switch to dark theme"
        self._toggle.setText("" if self._compact else wording)
        self._toggle.setToolTip(wording)
        self._toggle.setAccessibleName(wording)
        self._toggle.setIcon(theme.sidebar_icon("sun" if theme.is_dark else "moon"))

    def set_compact(self, compact: bool) -> None:
        """On a narrow window the sidebar keeps its icons and drops the words.

        Every control keeps its accessible name and its tooltip, so nothing is lost; the
        page beside it simply gets the room back.
        """
        if compact == self._compact:
            return
        self._compact = compact
        self.setFixedWidth(60 if compact else self._full_width)
        self._brand.setVisible(not compact)
        self._brand_sub.setVisible(not compact)
        for button, (name, _icon, _hint) in zip(self._buttons, SECTIONS):
            button.setText("" if compact else name)
        self._toggle.setText("" if compact else self._toggle.toolTip())

    def select(self, index: int) -> None:
        button = self._group.button(index)
        if button is not None:
            button.setChecked(True)
