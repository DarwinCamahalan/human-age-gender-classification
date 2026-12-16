"""Face detection and age/gender classification with the original OpenCV DNN models."""
from __future__ import annotations

import cv2
import numpy as np

from ..constants import (
    AGE_BUCKETS, BLOB_SIZE, FACE_CONFIDENCE, FACE_MEAN_VALUES, FACE_PADDING, GENDERS, MODEL_MEAN_VALUES,
)
from ..paths import model_file
from ..types import Detection


def padded_region(box: tuple[int, int, int, int], shape: tuple[int, ...]) -> tuple[int, int, int, int]:
    """Face box grown by FACE_PADDING and clamped to the frame (y1, y2, x1, x2), as the original did."""
    x1, y1, x2, y2 = box
    return (
        max(0, y1 - FACE_PADDING), min(y2 + FACE_PADDING, shape[0] - 1),
        max(0, x1 - FACE_PADDING), min(x2 + FACE_PADDING, shape[1] - 1),
    )


class AgeGenderClassifier:
    """Loads the three Caffe/TensorFlow networks once and classifies every face in a frame."""

    def __init__(self) -> None:
        self._face_net = cv2.dnn.readNet(model_file("opencv_face_detector_uint8.pb"), model_file("opencv_face_detector.pbtxt"))
        self._age_net = cv2.dnn.readNet(model_file("age_net.caffemodel"), model_file("age_deploy.prototxt"))
        self._gender_net = cv2.dnn.readNet(model_file("gender_net.caffemodel"), model_file("gender_deploy.prototxt"))

    def _face_boxes(self, frame: np.ndarray) -> list[tuple[tuple[int, int, int, int], float]]:
        height, width = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(frame, 1.0, BLOB_SIZE, FACE_MEAN_VALUES, swapRB=False)
        self._face_net.setInput(blob)
        detection = self._face_net.forward()
        boxes = []
        for i in range(detection.shape[2]):
            confidence = float(detection[0, 0, i, 2])
            if confidence > FACE_CONFIDENCE:
                box = (
                    int(detection[0, 0, i, 3] * width), int(detection[0, 0, i, 4] * height),
                    int(detection[0, 0, i, 5] * width), int(detection[0, 0, i, 6] * height),
                )
                boxes.append((box, confidence))
        return boxes

    def classify(self, frame: np.ndarray) -> list[Detection]:
        """Return one Detection per face. The frame must be the clean camera image, without drawings."""
        detections: list[Detection] = []
        for box, face_confidence in self._face_boxes(frame):
            y1, y2, x1, x2 = padded_region(box, frame.shape)
            face = frame[y1:y2, x1:x2]
            if face.size == 0:
                continue
            blob = cv2.dnn.blobFromImage(face, 1.0, BLOB_SIZE, MODEL_MEAN_VALUES, swapRB=False)
            self._gender_net.setInput(blob)
            gender_scores = self._gender_net.forward()[0]
            self._age_net.setInput(blob)
            age_scores = self._age_net.forward()[0]
            gender_idx, age_idx = int(gender_scores.argmax()), int(age_scores.argmax())
            detections.append(Detection(
                box=box, face_confidence=face_confidence,
                gender=GENDERS[gender_idx], gender_confidence=float(gender_scores[gender_idx]),
                age=AGE_BUCKETS[age_idx], age_confidence=float(age_scores[age_idx]),
            ))
        return detections
