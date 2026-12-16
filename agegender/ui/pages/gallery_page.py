"""Captured Images: filter, sort and page through the saved pictures.

The filters, the sort order and the result count sit together in one toolbar strip, all of
them the same kind of control; the grid below reflows to whatever the window is wide enough
for, with every card the same size; the page position follows the filters rather than
drifting out of step with them.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QPushButton, QScrollArea, QSizePolicy, QStackedLayout,
    QVBoxLayout, QWidget,
)

from ...constants import ITEMS_PER_PAGE
from ...core.log_store import filter_entries, known_ages, load_entries
from ...paths import images_dir
from ...types import LogEntry
from ..theme import theme
from ..widgets.basics import EmptyState, make_label
from ..widgets.image_dialog import ImageDialog
from ..widgets.thumb_card import CARD_W, ThumbCard


class GalleryPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("page")
        self._all: list[LogEntry] = []
        self._shown: list[LogEntry] = []
        self._page = 1

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)
        root.addWidget(make_label("Captured Images", "title"))
        root.addWidget(self._build_toolbar())

        self._stack = QStackedLayout()
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._grid_host = QWidget()
        self._grid_host.setObjectName("page")
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(14)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._scroll.setWidget(self._grid_host)
        self._scroll.setAccessibleName("Captured images")
        self._empty = EmptyState("No captured images", "", "image-off")
        self._stack.addWidget(self._scroll)
        self._stack.addWidget(self._empty)
        root.addLayout(self._stack, 1)

        foot = QHBoxLayout()
        self._prev, self._next = QPushButton("Previous"), QPushButton("Next")
        self._prev.setToolTip("Show the previous page of images")
        self._next.setToolTip("Show the next page of images")
        self._prev.setAccessibleName("Previous page")
        self._next.setAccessibleName("Next page")
        self._prev.clicked.connect(lambda: self._go(-1))
        self._next.clicked.connect(lambda: self._go(1))
        self._page_label = make_label("", "muted")
        self._page_label.setAccessibleName("Page position")
        theme.changed.connect(self._apply_theme)
        self._apply_theme()
        foot.addStretch()
        foot.addWidget(self._prev)
        foot.addWidget(self._page_label)
        foot.addWidget(self._next)
        foot.addStretch()
        root.addLayout(foot)

    def _build_toolbar(self) -> QFrame:
        """One strip holding every control, all of them dropdowns, plus the result count.

        It is laid out as a grid so it can fold onto a second line on a narrow window
        instead of squeezing its labels until they are unreadable.
        """
        bar = QFrame()
        bar.setObjectName("toolbar")
        bar.setAccessibleName("Filters")
        self._toolbar_grid = QGridLayout(bar)
        self._toolbar_grid.setContentsMargins(12, 9, 12, 9)
        self._toolbar_grid.setHorizontalSpacing(8)
        self._toolbar_grid.setVerticalSpacing(8)
        self._sort = self._combo(["Ascending", "Descending"])
        self._age = self._combo(["All"])
        self._gender = self._combo(["All", "Male", "Female"])
        self._filters: list[tuple[QWidget, QComboBox]] = []
        for text, combo, name in (("Sort Order:", self._sort, "Sort order"),
                                  ("Filter by Age:", self._age, "Filter by age"),
                                  ("Filter by Gender:", self._gender, "Filter by gender")):
            label = make_label(text, "muted")
            label.setBuddy(combo)
            label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            combo.setAccessibleName(name)
            combo.setToolTip(name)
            combo.setMinimumWidth(104)
            self._filters.append((label, combo))
        self._clear_button = QPushButton("Clear Filters")
        self._clear_button.setToolTip("Put every filter back to All and sort ascending")
        self._clear_button.setAccessibleName("Clear the filters")
        self._clear_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._clear_button.clicked.connect(self._clear)
        self._count = make_label("", "muted")
        self._count.setAccessibleName("Number of images shown")
        self._count.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self._toolbar_rows = -1
        self._lay_out_toolbar(1)
        return bar

    def _toolbar_width(self, rows: int) -> int:
        pairs = sum(label.sizeHint().width() + max(combo.sizeHint().width(), 104) + 14
                    for label, combo in self._filters)
        tail = self._clear_button.sizeHint().width() + self._count.sizeHint().width() + 24
        return max(pairs, tail) if rows == 2 else pairs + tail

    def _lay_out_toolbar(self, rows: int) -> None:
        if rows == self._toolbar_rows:
            return
        self._toolbar_rows = rows
        grid = self._toolbar_grid
        while grid.count():
            item = grid.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
        column = 0
        for label, combo in self._filters:
            grid.addWidget(label, 0, column)
            grid.addWidget(combo, 0, column + 1)
            column += 2
        if rows == 1:
            grid.addWidget(self._clear_button, 0, column)
            grid.setColumnStretch(column + 1, 1)
            grid.addWidget(self._count, 0, column + 2, Qt.AlignmentFlag.AlignRight)
        else:
            grid.setColumnStretch(column, 1)
            grid.addWidget(self._clear_button, 1, 0, 1, 2)
            grid.addWidget(self._count, 1, 2, 1, column, Qt.AlignmentFlag.AlignLeft)
        for widget in (self._clear_button, self._count, *[w for pair in self._filters for w in pair]):
            widget.setVisible(True)

    def _apply_theme(self) -> None:
        self._prev.setIcon(theme.icon("chevron-left"))
        self._next.setIcon(theme.icon("chevron-right"))
        self._clear_button.setIcon(theme.icon("funnel-x"))

    def _combo(self, items: list[str]) -> QComboBox:
        combo = QComboBox()
        combo.addItems(items)
        combo.activated.connect(lambda _=0: self._apply(reset_page=True))
        return combo

    def refresh(self) -> None:
        """Re-read the log; called whenever the page is shown or a capture happens."""
        existing = {p.name for p in images_dir().glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"}} if images_dir().exists() else set()
        self._all = [e for e in load_entries() if e.filename in existing]
        chosen = self._age.currentText()
        self._age.blockSignals(True)
        self._age.clear()
        self._age.addItems(["All", *known_ages(self._all)])
        self._age.setCurrentText(chosen if self._age.findText(chosen) >= 0 else "All")
        self._age.blockSignals(False)
        self._apply(reset_page=False)

    def _clear(self) -> None:
        self._sort.setCurrentIndex(0)
        self._age.setCurrentIndex(0)
        self._gender.setCurrentIndex(0)
        self._apply(reset_page=True)

    def _apply(self, reset_page: bool) -> None:
        entries = filter_entries(self._all, age=self._age.currentText(), gender=self._gender.currentText())
        entries.sort(key=lambda e: e.timestamp, reverse=self._sort.currentText() == "Descending")
        self._shown = entries
        pages = max(1, -(-len(entries) // ITEMS_PER_PAGE))
        self._page = 1 if reset_page else min(self._page, pages)
        self._render()

    def _go(self, delta: int) -> None:
        pages = max(1, -(-len(self._shown) // ITEMS_PER_PAGE))
        self._page = min(max(1, self._page + delta), pages)
        self._render()
        self._scroll.verticalScrollBar().setValue(0)

    def _render(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        start = (self._page - 1) * ITEMS_PER_PAGE
        page_items = self._shown[start:start + ITEMS_PER_PAGE]
        self._columns = self._column_count()
        for i, entry in enumerate(page_items):
            card = ThumbCard(entry, start + i)
            card.opened.connect(self._open)
            self._grid.addWidget(card, i // self._columns, i % self._columns,
                                 Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        for column in range(self._columns):  # a part-filled last row keeps the column pitch
            self._grid.setColumnMinimumWidth(column, CARD_W)
        self._grid.setColumnStretch(self._columns, 1)
        pages = max(1, -(-len(self._shown) // ITEMS_PER_PAGE))
        self._page_label.setText(f"Page {self._page} of {pages}")
        self._prev.setEnabled(self._page > 1)
        self._next.setEnabled(self._page < pages)
        noun = "image" if len(self._all) == 1 else "images"
        self._count.setText(f"Showing {len(self._shown)} of {len(self._all)} {noun}")
        self._stack.setCurrentWidget(self._scroll if page_items else self._empty)
        filtered = (self._age.currentText(), self._gender.currentText()) != ("All", "All")
        self._empty.set_text("No images match these filters" if filtered and self._all else "No captured images",
                             "Change the age or gender filter, or press Clear Filters." if filtered and self._all
                             else "Start the Realtime Video and a picture is saved every few seconds.")

    def _column_count(self) -> int:
        return max(1, (self._scroll.viewport().width() - 8) // (CARD_W + 14))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._lay_out_toolbar(1 if self.width() - 56 >= self._toolbar_width(1) else 2)
        if self._shown and self._column_count() != getattr(self, "_columns", 0):
            self._render()

    def _open(self, index: int) -> None:
        ImageDialog(self._shown, index, self).exec()
