"""Donut and bar charts drawn with QPainter so they follow the light and dark themes.

Each chart carries an accessible description holding the same figures it draws, so the
numbers are not available only to a mouse pointer. Shapes are outlined in a shade of their
own colour that reaches 3:1 against the card, so a pale age band is still identifiable.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from ..colour import readable
from ..theme import theme

Slice = tuple[str, int, str]  # label, count, colour


def crisp(rect: QRectF) -> QRectF:
    """Snap to the pixel grid so a one-pixel outline lands on one pixel rather than two half-lit ones."""
    left, top = round(rect.left()), round(rect.top())
    right, bottom = round(rect.right()), round(rect.bottom())
    return QRectF(left + 0.5, top + 0.5, max(1.0, right - left - 1), max(1.0, bottom - top - 1))


class _ThemedWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        theme.changed.connect(self.update)
        self.setMouseTracking(True)

    def describe(self, name: str, parts: list[str]) -> None:
        """Put the chart's own figures where the keyboard and a screen reader can reach them."""
        text = "; ".join(parts) if parts else "no data"
        self.setAccessibleName(name)
        self.setAccessibleDescription(text)
        self.setToolTip(f"{name}: {text}")


class DonutChart(_ThemedWidget):
    """Ring on the left, legend with counts and percentages on the right."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._slices: list[Slice] = []
        self._hover = -1
        self.setMinimumHeight(200)

    def set_data(self, slices: list[Slice]) -> None:
        self._slices = slices
        total = sum(s[1] for s in slices)
        self.describe("Share of captures", [f"{label} {count} ({count / total:.0%})" if total else f"{label} 0"
                                            for label, count, _ in slices])
        self.update()

    def _ring(self) -> QRectF:
        side = max(110.0, min(self.height() - 20, self.width() - 270))
        return QRectF(10, (self.height() - side) / 2, side, side)

    def _slice_at(self, pos: QPointF) -> int:
        ring, total = self._ring(), sum(s[1] for s in self._slices)
        centre = ring.center()
        dx, dy = pos.x() - centre.x(), pos.y() - centre.y()
        radius = (dx * dx + dy * dy) ** 0.5
        if not total or not (ring.width() * 0.3 <= radius <= ring.width() / 2):
            return -1
        angle = math.degrees(math.atan2(dx, -dy)) % 360  # 0 at the top, clockwise
        run = 0.0
        for i, (_, count, _) in enumerate(self._slices):
            run += count / total * 360
            if angle <= run:
                return i
        return -1

    def mouseMoveEvent(self, event) -> None:
        index = self._slice_at(event.position())
        if index != self._hover:
            self._hover = index
            self.update()
        if index >= 0:
            label, count, _ = self._slices[index]
            QToolTip.showText(event.globalPosition().toPoint(), f"{label}: {count}", self)

    def leaveEvent(self, _event) -> None:
        self._hover = -1
        self.update()

    def paintEvent(self, _event) -> None:
        p = theme.palette
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(s[1] for s in self._slices)
        ring = self._ring()
        thickness = ring.width() * 0.2
        arc = ring.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2)
        pen = QPen(QColor(p.border), thickness)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        painter.setPen(pen)
        painter.drawEllipse(arc)
        if total:
            start = 90 * 16
            for i, (_, count, color) in enumerate(self._slices):
                if not count:
                    continue
                span = -int(count / total * 360 * 16)
                width = thickness + (6 if i == self._hover else 0)
                edge = QPen(QColor(readable(color, p.surface, 3.0)), width + 2)
                edge.setCapStyle(Qt.PenCapStyle.FlatCap)
                painter.setPen(edge)
                painter.drawArc(arc, start, span)
                pen = QPen(QColor(color), width)
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
                painter.setPen(pen)
                painter.drawArc(arc, start, span)
                start += span
        painter.setPen(QColor(p.text))
        big = QFont(self.font())
        big.setPixelSize(26)
        big.setWeight(QFont.Weight.DemiBold)
        painter.setFont(big)
        painter.drawText(ring.adjusted(0, -10, 0, 0), Qt.AlignmentFlag.AlignCenter, str(total))
        small = QFont(self.font())
        small.setPixelSize(11)
        painter.setFont(small)
        painter.setPen(QColor(p.muted))
        painter.drawText(ring.adjusted(0, 28, 0, 0), Qt.AlignmentFlag.AlignCenter, "captures")
        # legend
        x, row = ring.right() + 28, 22
        top = max(8, (self.height() - row * len(self._slices)) / 2)
        for i, (label, count, color) in enumerate(self._slices):
            y = top + i * row
            painter.setPen(QPen(QColor(readable(color, p.surface, 3.0)), 1))
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRectF(x + 0.5, y + 5.5, 10, 10), 2, 2)
            painter.setPen(QColor(p.text))
            painter.setFont(self.font())
            painter.drawText(QRectF(x + 18, y, 90, row), Qt.AlignmentFlag.AlignVCenter, label)
            painter.setPen(QColor(p.muted))
            share = f"{count / total:.1%}" if total else "0.0%"
            painter.drawText(QRectF(x + 110, y, 80, row), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, f"{count}  ({share})")


class BarChart(_ThemedWidget):
    """Vertical bars with a count above each bar, light gridlines and an axis label under each."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bars: list[Slice] = []
        self._rects: list[QRectF] = []
        self.setMinimumHeight(200)

    def set_data(self, bars: list[Slice]) -> None:
        self._bars = bars
        self.describe("Bar chart", [f"{label} {count}" for label, count, _ in bars])
        self.update()

    def mouseMoveEvent(self, event) -> None:
        for (label, count, _), rect in zip(self._bars, self._rects):
            if rect.adjusted(-4, -400, 4, 0).contains(event.position()):
                QToolTip.showText(event.globalPosition().toPoint(), f"{label}: {count}", self)
                return
        QToolTip.hideText()

    def paintEvent(self, _event) -> None:
        p = theme.palette
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right, top, bottom = 34, 8, 22, 28
        plot = QRectF(left, top, self.width() - left - right, self.height() - top - bottom)
        peak = max([c for _, c, _ in self._bars] + [1])
        step = 1 if peak <= 5 else max(1, round(peak / 5))
        ceiling = ((peak + step - 1) // step) * step
        small = QFont(self.font())
        small.setPixelSize(11)
        painter.setFont(small)
        for tick in range(0, ceiling + 1, step):
            y = plot.bottom() - plot.height() * tick / ceiling
            painter.setPen(QPen(QColor(p.border), 1))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(QColor(p.muted))
            painter.drawText(QRectF(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(tick))
        self._rects = []
        n = max(len(self._bars), 1)
        slot = plot.width() / n
        width = min(slot * 0.62, 44)
        for i, (label, count, color) in enumerate(self._bars):
            height = plot.height() * count / ceiling
            rect = QRectF(plot.left() + slot * i + (slot - width) / 2, plot.bottom() - height, width, height)
            self._rects.append(rect)
            painter.setPen(QPen(QColor(readable(color, p.surface, 3.0)), 1))
            painter.setBrush(QColor(color))
            edged = crisp(rect)
            painter.drawRoundedRect(edged, 3, 3) if height > 3 else painter.drawRect(edged)
            painter.setPen(QColor(p.text))
            painter.drawText(QRectF(rect.left() - 10, rect.top() - 18, rect.width() + 20, 16), Qt.AlignmentFlag.AlignCenter, str(count))
            painter.setPen(QColor(p.muted))
            painter.drawText(QRectF(plot.left() + slot * i, plot.bottom() + 6, slot, 16), Qt.AlignmentFlag.AlignCenter, label)
