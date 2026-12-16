"""Background thread that reads frames, classifies faces and captures an image every few seconds."""
from __future__ import annotations

import time
from datetime import datetime

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from ..constants import DEFAULT_CAPTURE_INTERVAL
from .capture import save_capture
from .classifier import AgeGenderClassifier


class VideoWorker(QThread):
    """Emits annotated-ready frames. `source` is a camera index or a path to a video file."""

    loading = Signal()
    frame_ready = Signal(QImage, list, float)  # image, detections, frames per second
    captured = Signal(object)  # LogEntry
    failed = Signal(str)

    def __init__(self, source: int | str, mirror: bool, interval: float = DEFAULT_CAPTURE_INTERVAL,
                 auto_capture: bool = True, parent=None) -> None:
        super().__init__(parent)
        self._source, self._mirror = source, mirror
        self.interval, self.auto_capture = float(interval), auto_capture
        self._running = True
        self._capture_requested = False

    def stop(self) -> None:
        self._running = False

    def capture_now(self) -> None:
        self._capture_requested = True

    def run(self) -> None:
        """Never let an exception escape the thread: every failure becomes a message in the panel."""
        try:
            self._loop()
        except Exception as exc:  # pragma: no cover - last resort, so the app cannot die in a thread
            self.failed.emit(f"The video stopped unexpectedly: {exc}")

    def _loop(self) -> None:
        self.loading.emit()
        try:
            classifier = AgeGenderClassifier()
        except cv2.error as exc:
            self.failed.emit(f"The models could not be loaded. Check the .caffemodel and .pb files "
                             f"next to main.py. ({exc})")
            return
        video = cv2.VideoCapture(self._source)
        if not video.isOpened():
            self.failed.emit("No camera or video file could be opened. Check that a camera is connected and free.")
            return
        is_file = isinstance(self._source, str)
        file_fps = video.get(cv2.CAP_PROP_FPS) or 25.0
        last_capture = datetime.now()
        previous = time.perf_counter()
        fps = 0.0
        while self._running:
            ok, frame = video.read()
            if not ok:
                if is_file:  # loop a file so a demo never ends
                    video.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                self.failed.emit("The camera stopped sending frames.")
                break
            if self._mirror:
                frame = cv2.flip(frame, 1)
            try:
                detections = classifier.classify(frame)
            except cv2.error as exc:  # a malformed frame must not end the session
                self.failed.emit(f"A frame could not be read: {exc}")
                break
            now = datetime.now()
            wanted = self._capture_requested or (self.auto_capture and (now - last_capture).total_seconds() >= self.interval)
            if detections and wanted:
                try:
                    entry = save_capture(frame, detections, now)
                except OSError as exc:
                    self.failed.emit(f"The image could not be saved: {exc}")
                    break
                self.captured.emit(entry)
                last_capture, self._capture_requested = now, False
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            height, width = rgb.shape[:2]
            image = QImage(rgb.data, width, height, 3 * width, QImage.Format.Format_RGB888).copy()
            tick = time.perf_counter()
            fps = 0.9 * fps + 0.1 / max(tick - previous, 1e-6) if fps else 1.0 / max(tick - previous, 1e-6)
            self.frame_ready.emit(image, detections, fps)
            if is_file:  # pace file playback to its own frame rate
                time.sleep(max(0.0, 1.0 / file_fps - (time.perf_counter() - tick)))
            previous = tick
        video.release()
