"""Main window: sidebar, one page per section, theme handling."""
from __future__ import annotations

from PySide6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QStackedWidget, QWidget

from .theme import theme
from .pages.analytics_page import AnalyticsPage
from .pages.gallery_page import GalleryPage
from .pages.live_page import LivePage
from .pages.logs_page import LogsPage
from .widgets.sidebar import Sidebar


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Human Age & Gender Classification")
        self.resize(1366, 768)
        self.setMinimumSize(760, 500)  # still usable on a small screen
        root = QWidget()
        root.setObjectName("root")
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.sidebar = Sidebar()
        self.live, self.gallery, self.analytics, self.logs = LivePage(), GalleryPage(), AnalyticsPage(), LogsPage()
        self.pages = QStackedWidget()
        for page in (self.live, self.gallery, self.analytics, self.logs):
            self.pages.addWidget(page)
        layout.addWidget(self.sidebar)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        self.sidebar.selected.connect(self.show_section)
        self.live.captured_callback = self._on_capture  # keep the other pages in step
        theme.changed.connect(self._apply_theme)
        self._apply_theme()
        self.show_section(0)

    def _on_capture(self) -> None:
        """A new picture was saved: re-read it on whichever page is showing."""
        page = self.pages.currentWidget()
        if page is not self.live and hasattr(page, "refresh"):
            page.refresh()

    def show_section(self, index: int) -> None:
        self.sidebar.select(index)
        self.pages.setCurrentIndex(index)
        page = self.pages.currentWidget()
        if hasattr(page, "refresh"):
            page.refresh()

    def _apply_theme(self) -> None:
        QApplication.instance().setStyleSheet(theme.stylesheet())

    COMPACT_BELOW = 1040  # narrower than this and the sidebar keeps only its icons

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.sidebar.set_compact(self.width() < self.COMPACT_BELOW)

    def closeEvent(self, event) -> None:
        self.live.shutdown()
        super().closeEvent(event)
