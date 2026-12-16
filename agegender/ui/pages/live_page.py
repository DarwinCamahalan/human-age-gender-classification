"""Realtime Video: live camera or video file with detections, capture controls and a session summary."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
    QSpinBox, QSplitter, QVBoxLayout, QWidget,
)

from ...constants import AGE_COLORS, DEFAULT_CAPTURE_INTERVAL
from ...core.video_worker import VideoWorker
from ...types import Detection, LogEntry
from ..theme import theme
from ..widgets.basics import Card, Chip, gender_chip, make_label
from ..widgets.video_view import VideoView

CAMERA_LABEL = "Camera 0"
FILE_LABEL = "Video file..."


class LivePage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("page")
        self._worker: VideoWorker | None = None
        self._file: str | None = None
        self._captures = 0
        self.captured_callback = lambda: None  # set by the window so other pages refresh

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)
        head = QHBoxLayout()
        head.addWidget(make_label("Live Video Capture", "title"))
        head.addStretch()
        self._status = make_label("Stopped", "muted")
        self._status.setAccessibleName("Video status")
        head.addWidget(self._status)
        root.addLayout(head)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(12)
        self.video = VideoView()
        split.addWidget(self.video)
        panel = QScrollArea()
        panel.setWidgetResizable(True)
        panel.setMinimumWidth(240)
        panel.setWidget(self._build_side_panel())
        panel.setAccessibleName("Camera controls")
        split.addWidget(panel)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        split.setSizes([900, 300])
        root.addWidget(split, 1)

    def _build_side_panel(self) -> QWidget:
        side = QWidget()
        side.setObjectName("page")
        side.setMinimumWidth(230)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        source = Card("Source")
        source_label = make_label("Where the video comes from", "muted", wrap=True)
        self._source = QComboBox()
        self._source.addItems([CAMERA_LABEL, FILE_LABEL])
        self._source.setAccessibleName("Video source")
        self._source.setToolTip("Read from the camera, or from a video file")
        source_label.setBuddy(self._source)
        self._source.activated.connect(self._source_picked)
        self._file_label = make_label("", "muted", wrap=True)
        self._file_label.setAccessibleName("Chosen video file")
        self._file_label.hide()
        self._mirror = QCheckBox("Mirror image")
        self._mirror.setChecked(True)
        self._mirror.setToolTip("Flip the picture left to right, as a mirror would")
        self._mirror.setAccessibleName("Mirror image")
        self._toggle = QPushButton("Start")
        self._toggle.setObjectName("primary")
        self._toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle.setToolTip("Start reading the video source")
        self._toggle.setAccessibleName("Start the video")
        self._toggle.clicked.connect(self._toggle_running)
        for widget in (source_label, self._source, self._file_label, self._mirror, self._toggle):
            source.body.addWidget(widget)
        layout.addWidget(source)

        capture = Card("Capture")
        self._auto = QCheckBox("Capture automatically")
        self._auto.setChecked(True)
        self._auto.setToolTip("Save a picture at a fixed interval while a face is in view")
        self._auto.setAccessibleName("Capture automatically")
        self._auto.toggled.connect(self._apply_capture_settings)
        row = QHBoxLayout()
        interval_label = make_label("Every", "muted")
        row.addWidget(interval_label)
        self._interval = QSpinBox()
        self._interval.setRange(2, 600)
        self._interval.setValue(DEFAULT_CAPTURE_INTERVAL)
        self._interval.setSuffix(" s")
        self._interval.setAccessibleName("Seconds between captures")
        self._interval.setToolTip("Seconds between automatic captures")
        interval_label.setBuddy(self._interval)
        self._interval.lineEdit().setAccessibleName("Seconds between captures")
        self._interval.valueChanged.connect(self._apply_capture_settings)
        row.addWidget(self._interval)
        row.addStretch()
        self._now = QPushButton("Capture now")
        self._now.setEnabled(False)
        self._now.setToolTip("Save a picture of what the camera sees right now")
        self._now.setAccessibleName("Capture an image now")
        self._now.clicked.connect(lambda: self._worker and self._worker.capture_now())
        self._count = make_label("0 images captured this session", "muted", wrap=True)
        self._count.setAccessibleName("Captures this session")
        capture.body.addWidget(self._auto)
        capture.body.addLayout(row)
        capture.body.addWidget(self._now)
        capture.body.addWidget(self._count)
        layout.addWidget(capture)

        self._in_view = Card("In view")
        self._in_view_rows = QVBoxLayout()
        self._in_view_rows.setSpacing(6)
        self._in_view.body.addLayout(self._in_view_rows)
        self._set_in_view([])
        layout.addWidget(self._in_view)
        layout.addStretch()
        theme.changed.connect(self._apply_theme)
        self._apply_theme()
        return side

    def _apply_theme(self) -> None:
        running = self._worker is not None
        self._toggle.setIcon(theme.icon("square" if running else "play",
                                        color="#ffffff" if running else theme.palette.ink_text))
        self._now.setIcon(theme.icon("camera", disabled=theme.palette.muted))

    # source and control handling
    def _source_picked(self, index: int) -> None:
        if self._source.itemText(index) == FILE_LABEL:
            path, _ = QFileDialog.getOpenFileName(self, "Choose a video file", str(Path.home()), "Video (*.mp4 *.avi *.mov *.mkv *.m4v)")
            if path:
                self.use_file(path)
            else:
                self._source.setCurrentIndex(0)

    def use_file(self, path: str) -> None:
        self._file = path
        self._source.setCurrentIndex(1)
        self._file_label.setText(Path(path).name)
        self._file_label.show()
        self._mirror.setChecked(False)

    def _toggle_running(self) -> None:
        self.stop() if self._worker else self.start()

    def start(self) -> None:
        if self._worker is not None:
            return
        source: int | str = self._file if (self._source.currentIndex() == 1 and self._file) else 0
        if isinstance(source, str) and not Path(source).exists():
            self._on_failed(f"That video file is no longer there: {Path(source).name}")
            return
        self._worker = VideoWorker(source, self._mirror.isChecked(), self._interval.value(), self._auto.isChecked(), self)
        self._worker.loading.connect(lambda: (self.video.show_loading(), self._status.setText("Loading models...")))
        self._worker.frame_ready.connect(self._on_frame)
        self._worker.captured.connect(self._on_captured)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._on_finished)
        self._toggle.setText("Stop")
        self._toggle.setObjectName("stop")
        self._toggle.setToolTip("Stop reading the video source")
        self._toggle.setAccessibleName("Stop the video")
        self._restyle(self._toggle)
        self._apply_theme()
        self._source.setEnabled(False)
        self._mirror.setEnabled(False)
        self._now.setEnabled(True)
        self._worker.start()

    def stop(self) -> None:
        if self._worker:
            self._worker.stop()
            self._worker.wait(3000)
        self._reset_controls()

    def _reset_controls(self) -> None:
        self._worker = None
        self._toggle.setText("Start")
        self._toggle.setObjectName("primary")
        self._toggle.setToolTip("Start reading the video source")
        self._toggle.setAccessibleName("Start the video")
        self._restyle(self._toggle)
        self._apply_theme()
        self._source.setEnabled(True)
        self._mirror.setEnabled(True)
        self._now.setEnabled(False)
        self._status.setText("Stopped")
        self._set_in_view([])

    @staticmethod
    def _restyle(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def _apply_capture_settings(self) -> None:
        if self._worker:
            self._worker.interval, self._worker.auto_capture = float(self._interval.value()), self._auto.isChecked()

    # worker signals
    def _on_frame(self, image: QImage, detections: list[Detection], fps: float) -> None:
        self.video.show_frame(image, detections, fps)
        self._status.setText("Live")
        self._set_in_view(detections)

    def _on_captured(self, _entry: LogEntry) -> None:
        self._captures += 1
        self._count.setText(f"{self._captures} image{'s' if self._captures != 1 else ''} captured this session")
        self.video.show_toast("Image captured successfully")
        self.captured_callback()

    def _on_failed(self, message: str) -> None:
        """A missing camera, a missing model file or a dropped frame: say so in the panel, never crash."""
        self.video.show_error(message)
        self._status.setText("Stopped")

    def _on_finished(self) -> None:
        if self._worker is not None and not self._worker.isRunning():
            self._reset_controls()

    def _set_in_view(self, detections: list[Detection]) -> None:
        while self._in_view_rows.count():
            item = self._in_view_rows.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not detections:
            self._in_view_rows.addWidget(make_label("No faces in view.", "muted"))
            return
        for d in detections[:4]:
            row = QHBoxLayout()
            row.setSpacing(6)
            row.addWidget(gender_chip(d.gender, d.gender_confidence))
            row.addWidget(Chip(f"{d.age}  {d.age_confidence:.0%}", AGE_COLORS.get(d.age, "#888888")))
            row.addStretch()
            holder = QWidget()
            holder.setLayout(row)
            row.setContentsMargins(0, 0, 0, 0)
            self._in_view_rows.addWidget(holder)

    def shutdown(self) -> None:
        self.stop()
