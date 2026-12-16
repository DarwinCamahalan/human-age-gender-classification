"""Fixed values shared by the detector, the log and the interface."""
from __future__ import annotations

AGE_BUCKETS: tuple[str, ...] = ("11-15", "16-20", "21-25", "26-30", "31-35", "36-40", "41-45", "46-50", "51-55")
GENDERS: tuple[str, ...] = ("Male", "Female")

MODEL_MEAN_VALUES = (78.4263377603, 87.7689143744, 114.895847746)
FACE_MEAN_VALUES = (104, 117, 123)
BLOB_SIZE = (227, 227)
FACE_CONFIDENCE = 0.7
FACE_PADDING = 20

DEFAULT_CAPTURE_INTERVAL = 10  # seconds, same as the original app
ITEMS_PER_PAGE = 20

# Colours carried over from the original charts.
GENDER_COLORS = {"Male": "#038cfc", "Female": "#f803fc"}
AGE_COLORS = {
    "11-15": "#adfc03", "16-20": "#62fc03", "21-25": "#03fc90", "26-30": "#03fcf4", "31-35": "#0398fc",
    "36-40": "#a103fc", "41-45": "#db03fc", "46-50": "#6b047a", "51-55": "#472d01",
}
FACE_BOX_BGR = (0, 0, 255)  # the red box of the original
