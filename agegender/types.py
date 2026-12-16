"""Plain data records passed between the detector, the log and the interface."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Detection:
    """One face found in a frame, with the age and gender read from it."""
    box: tuple[int, int, int, int]  # x1, y1, x2, y2 in frame pixels
    face_confidence: float
    gender: str
    gender_confidence: float
    age: str
    age_confidence: float


@dataclass(frozen=True)
class LogEntry:
    """One row of log.json. Field names on disk are the ones the original app wrote."""
    date: str  # YYYY-MM-DD
    time: str  # HH:MM:SS
    gender: str
    age: str
    filename: str

    @property
    def timestamp(self) -> datetime:
        try:
            return datetime.strptime(f"{self.date} {self.time}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return datetime.min

    @classmethod
    def from_dict(cls, raw: dict[str, str]) -> "LogEntry":
        return cls(
            date=raw.get("Date", ""), time=raw.get("Time", ""), gender=raw.get("Gender", ""),
            age=raw.get("Age", ""), filename=raw.get("Image Captured Filename", ""),
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "Date": self.date, "Time": self.time, "Gender": self.gender, "Age": self.age,
            "Image Captured Filename": self.filename,
        }
