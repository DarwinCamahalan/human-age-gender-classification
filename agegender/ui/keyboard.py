"""Keyboard behaviour that Qt does not give for free.

Qt activates the button that has focus with Space, but Return only reaches the dialog's
default button. People expect both keys to work on whatever is focused, so this filter
clicks the focused button on Return as well.
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QAbstractButton, QApplication


class ReturnActivatesFocus(QObject):
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            widget = QApplication.focusWidget()
            if isinstance(widget, QAbstractButton) and widget.isEnabled() and widget.isVisible():
                widget.animateClick()
                return True
        return super().eventFilter(watched, event)


def install(app: QApplication) -> ReturnActivatesFocus:
    handler = ReturnActivatesFocus(app)
    app.installEventFilter(handler)
    return handler
