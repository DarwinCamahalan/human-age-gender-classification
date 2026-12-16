"""Saving a captured frame: faces blurred for privacy, boxes and labels drawn, and a log row written."""
from __future__ import annotations

from datetime import datetime

import cv2
import numpy as np

from ..constants import FACE_BOX_BGR
from ..paths import images_dir
from ..types import Detection, LogEntry
from .classifier import padded_region
from .log_store import append_entry

_FONT = cv2.FONT_HERSHEY_DUPLEX


def draw_labels(frame: np.ndarray, detection: Detection) -> None:
    """Red box plus the 'Gender' and 'Age' lines under it, as the original drew them."""
    x1, y1, x2, y2 = detection.box
    cv2.rectangle(frame, (x1, y1), (x2, y2), FACE_BOX_BGR, 2)
    margin = 5
    y = y2
    for text in (f"Gender: {detection.gender}", f"Age: {detection.age}"):
        height = cv2.getTextSize(text, _FONT, 0.6, 1)[0][1]
        y += height + margin
        cv2.putText(frame, text, (x1, y), _FONT, 0.6, (255, 255, 255), 1, cv2.LINE_AA)


def save_capture(clean_frame: np.ndarray, detections: list[Detection], now: datetime | None = None) -> LogEntry:
    """Write the image to captured_images/ and append to log.json. The last face is the one logged, as before."""
    now = now or datetime.now()
    out = clean_frame.copy()
    for detection in detections:
        y1, y2, x1, x2 = padded_region(detection.box, out.shape)
        out[y1:y2, x1:x2] = cv2.GaussianBlur(out[y1:y2, x1:x2], (99, 99), 30)
        draw_labels(out, detection)
    folder = images_dir()
    folder.mkdir(parents=True, exist_ok=True)
    last = detections[-1]
    number = len(list(folder.iterdir())) + 1
    filename = f"{last.age}_{last.gender}_{now.strftime('%Y%m%d%H%M%S')}_{number}.png"
    cv2.imwrite(str(folder / filename), out)
    entry = LogEntry(date=now.strftime("%Y-%m-%d"), time=now.strftime("%H:%M:%S"), gender=last.gender, age=last.age, filename=filename)
    append_entry(entry)
    return entry
