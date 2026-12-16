"""Logs: every capture as a sortable, searchable table. Enter or double-click opens the image."""
from __future__ import annotations

import csv

from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtGui import QBrush, QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView, QFileDialog, QMessageBox, QHBoxLayout, QHeaderView, QLineEdit, QPushButton, QStackedLayout, QTableView, QVBoxLayout, QWidget

from ...core.log_store import load_entries
from ...types import LogEntry
from ..theme import gender_text, theme
from ..widgets.basics import EmptyState, make_label
from ..widgets.image_dialog import ImageDialog

HEADERS = ("Date", "Time", "Gender", "Age", "Image Captured Filename")
SORT_ROLE = Qt.ItemDataRole.UserRole + 1
ENTRY_ROLE = Qt.ItemDataRole.UserRole + 2


class _Proxy(QSortFilterProxyModel):
    """Search matches any column; sorting uses the real timestamp, not the displayed text."""

    def filterAcceptsRow(self, row: int, parent) -> bool:
        needle = self.filterRegularExpression().pattern().lower()
        if not needle:
            return True
        model = self.sourceModel()
        return any(needle in (model.item(row, c).text() or "").lower() for c in range(model.columnCount()))


class LogsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("page")
        self._entries: list[LogEntry] = []
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)
        head = QHBoxLayout()
        head.addWidget(make_label("Logs", "title"))
        head.addStretch()
        self._count = make_label("", "muted")
        self._count.setAccessibleName("Number of records shown")
        self._count.setMinimumWidth(140)
        self._count.setAlignment(Qt.AlignmentFlag.AlignRight)
        head.addWidget(self._count)
        root.addLayout(head)

        bar = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search date, gender, age or filename")
        self._search.setClearButtonEnabled(True)
        self._search.setMaximumWidth(360)
        self._search.setAccessibleName("Search the log")
        self._search.setToolTip("Search date, gender, age or filename")
        search_label = make_label("Search", "muted")
        search_label.setBuddy(self._search)
        bar.addWidget(search_label)
        bar.addWidget(self._search)
        bar.addStretch()
        self._export = QPushButton("Export CSV")
        self._export.setToolTip("Save every record to a CSV file")
        self._export.setAccessibleName("Export the log to CSV")
        self._export.clicked.connect(self._export_csv)
        bar.addWidget(self._export)
        theme.changed.connect(self._apply_theme)
        root.addLayout(bar)

        self._model = QStandardItemModel(0, len(HEADERS))
        self._model.setHorizontalHeaderLabels(HEADERS)
        self._proxy = _Proxy()
        self._proxy.setSourceModel(self._model)
        self._proxy.setSortRole(SORT_ROLE)
        self._search.textChanged.connect(self._on_search)
        self._table = QTableView()
        self._table.setModel(self._proxy)
        self._table.setAlternatingRowColors(True)
        self._table.setSortingEnabled(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().hide()
        self._table.verticalHeader().setDefaultSectionSize(38)
        self._table.setShowGrid(False)
        header = self._table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column, width in enumerate((170, 110, 110, 100)):
            self._table.setColumnWidth(column, width)
        self._table.doubleClicked.connect(self._open)
        self._table.activated.connect(self._open)  # Return on the focused row
        self._table.setAccessibleName("Capture log")
        self._table.setToolTip("Press Return on a row to open its image")

        self._stack = QStackedLayout()
        self._stack.addWidget(self._table)
        self._stack.addWidget(EmptyState("Log file is empty",
                                         "Captured images are recorded here with their date, time, gender and age.",
                                         "table-2"))
        root.addLayout(self._stack, 1)
        self._export.setIcon(theme.icon("download"))

    def refresh(self) -> None:
        self._entries = load_entries()
        self._model.removeRows(0, self._model.rowCount())
        for i, e in enumerate(self._entries):
            stamp = e.timestamp
            cells = [f"{stamp:%B %d, %Y}", f"{stamp:%I:%M %p}", e.gender, e.age, e.filename]
            keys = [stamp, stamp.time(), e.gender, e.age, e.filename]
            items = []
            for text, key in zip(cells, keys):
                item = QStandardItem(text)
                item.setData(key, SORT_ROLE)
                item.setData(i, ENTRY_ROLE)
                items.append(item)
            items[2].setForeground(QBrush(QColor(gender_text(e.gender, theme.palette))))
            self._model.appendRow(items)
        self._table.sortByColumn(-1, Qt.SortOrder.AscendingOrder)
        self._stack.setCurrentIndex(0 if self._entries else 1)
        self._update_count()

    def _on_search(self, text: str) -> None:
        self._proxy.setFilterRegularExpression(text)
        self._update_count()

    def _update_count(self) -> None:
        self._count.setText(f"{self._proxy.rowCount()} of {len(self._entries)} records")

    def _open(self, index) -> None:
        source = self._proxy.mapToSource(index)
        entry_index = self._model.item(source.row(), 0).data(ENTRY_ROLE)
        ImageDialog([self._entries[entry_index]], 0, self).exec()

    def _apply_theme(self) -> None:
        self._export.setIcon(theme.icon("download"))
        self.refresh()  # the gender column is tinted per theme

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export logs", "age-gender-log.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(HEADERS)
                for e in self._entries:
                    writer.writerow([e.date, e.time, e.gender, e.age, e.filename])
        except OSError as error:
            QMessageBox.warning(self, "Export failed", f"The file could not be written: {error}")
