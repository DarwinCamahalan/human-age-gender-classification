"""Live video panel: the frame, red face boxes with age and gender chips, a LIVE badge and capture toast."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...types import Detection
from ..theme import (
    CAPTURE_TOAST_BG, CAPTURE_TOAST_TEXT, ON_VIDEO, ON_VIDEO_MUTED, OVERLAY_ALPHA, face_box, theme,
)


class VideoView(QWidget):
    """Draws the latest frame scaled to fit, with overlays in widget space so they stay crisp."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._image: QImage | None = None
        self._detections: list[Detection] = []
        self._fps = 0.0
        self._state = "idle"  # idle | loading | live | error
        self._message = ""
        self._toast = ""
        self._toast_timer = QTimer(self, singleShot=True, interval=2000)
        self._toast_timer.timeout.connect(self._clear_toast)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(320, 240)
        self.setAccessibleName("Live video")
        self.setAccessibleDescription("No video source running.")
        theme.changed.connect(self.update)

    def show_idle(self) -> None:
        self._image, self._detections, self._state, self._message = None, [], "idle", ""
        self._announce("No video source running. Choose a camera or a video file, then press Start.")
        self.update()

    def _announce(self, text: str) -> None:
        self.setAccessibleDescription(text)
        self.setToolTip(text)

    def show_loading(self) -> None:
        self._image, self._detections, self._state = None, [], "loading"
        self._announce("Loading the face, age and gender networks.")
        self.update()

    def show_error(self, message: str) -> None:
        self._image, self._detections, self._state, self._message = None, [], "error", message
        self._announce(f"Video stopped. {message}")
        self.update()

    def show_frame(self, image: QImage, detections: list[Detection], fps: float) -> None:
        self._image, self._detections, self._fps, self._state = image, detections, fps, "live"
        if detections:
            self._announce("Live. " + "; ".join(f"{d.gender}, age {d.age}" for d in detections))
        else:
            self._announce("Live. No face in view.")
        self.update()

    def show_toast(self, text: str) -> None:
        self._toast = text
        self.setAccessibleDescription(text)
        self._toast_timer.start()
        self.update()

    def _clear_toast(self) -> None:
        self._toast = ""
        self.update()

    def _fit(self) -> QRectF:
        if not self._image:
            return QRectF(self.rect())
        scale = min(self.width() / self._image.width(), self.height() / self._image.height())
        w, h = self._image.width() * scale, self._image.height() * scale
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def paintEvent(self, _event) -> None:
        p = theme.palette
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 8, 8)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), QColor(p.video_bg))
        if self._image:
            area = self._fit()
            painter.drawImage(area, self._image)
            self._paint_detections(painter, area)
            self._paint_badges(painter, area)
        else:
            self._paint_placeholder(painter)
        if self._toast:
            self._paint_toast(painter)

    def _paint_placeholder(self, painter: QPainter) -> None:
        heading = {"idle": "No video source running", "loading": "Loading models...", "error": "Video stopped"}[self._state]
        hint = {"idle": "Choose a camera or a video file, then press Start.", "loading": "The face, age and gender networks are loading.",
                "error": self._message}[self._state]
        painter.setPen(QColor(ON_VIDEO))
        font = QFont(self.font())
        font.setPixelSize(17)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(self.rect().adjusted(0, -16, 0, 0), Qt.AlignmentFlag.AlignCenter, heading)
        font.setPixelSize(13)
        font.setWeight(QFont.Weight.Normal)
        painter.setFont(font)
        painter.setPen(QColor(ON_VIDEO_MUTED))
        painter.drawText(self.rect().adjusted(24, 30, -24, 0), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter
                         | Qt.TextFlag.TextWordWrap, hint)

    def _paint_detections(self, painter: QPainter, area: QRectF) -> None:
        sx, sy = area.width() / self._image.width(), area.height() / self._image.height()
        font = QFont(self.font())
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        for d in self._detections:
            x1, y1, x2, y2 = d.box
            box = QRectF(area.left() + x1 * sx, area.top() + y1 * sy, (x2 - x1) * sx, (y2 - y1) * sy)
            painter.setPen(QPen(QColor(face_box(theme.palette)), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(box)
            lines = [f"Gender: {d.gender}  {d.gender_confidence:.0%}", f"Age: {d.age}  {d.age_confidence:.0%}"]
            width = max(metrics.horizontalAdvance(t) for t in lines) + 16
            height = len(lines) * (metrics.height() + 2) + 8
            tag = QRectF(box.left(), box.bottom() + 4, width, height)
            if tag.bottom() > area.bottom():
                tag.moveBottom(box.top() - 4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, round(255 * OVERLAY_ALPHA)))
            painter.drawRoundedRect(tag, 4, 4)
            painter.setPen(QColor(ON_VIDEO))
            for i, text in enumerate(lines):
                painter.drawText(QRectF(tag.left() + 8, tag.top() + 4 + i * (metrics.height() + 2), width, metrics.height()),
                                 Qt.AlignmentFlag.AlignVCenter, text)

    def _paint_badges(self, painter: QPainter, area: QRectF) -> None:
        font = QFont(self.font())
        font.setPixelSize(11)
        font.setWeight(QFont.Weight.Bold)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        for text, right, dot in ((f"LIVE   {self._fps:.0f} fps", False, True),
                                 (f"{len(self._detections)} face{'s' if len(self._detections) != 1 else ''}", True, False)):
            width = metrics.horizontalAdvance(text) + (34 if dot else 22)
            rect = QRectF(area.right() - width - 12 if right else area.left() + 12, area.top() + 12, width, 24)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, round(255 * OVERLAY_ALPHA)))
            painter.drawRoundedRect(rect, 4, 4)
            if dot:
                painter.setBrush(QColor(face_box(theme.palette)))
                painter.drawEllipse(QRectF(rect.left() + 10, rect.center().y() - 4, 8, 8))
            painter.setPen(QColor(ON_VIDEO))
            painter.drawText(rect.adjusted(24 if dot else 0, 0, 0, 0), Qt.AlignmentFlag.AlignCenter, text)

    def _paint_toast(self, painter: QPainter) -> None:
        font = QFont(self.font())
        font.setPixelSize(13)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        width = QFontMetrics(font).horizontalAdvance(self._toast) + 36
        rect = QRectF((self.width() - width) / 2, self.height() - 58, width, 36)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(CAPTURE_TOAST_BG))  # the green of the original notification
        painter.drawRoundedRect(rect, 6, 6)
        painter.setPen(QColor(CAPTURE_TOAST_TEXT))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._toast)
