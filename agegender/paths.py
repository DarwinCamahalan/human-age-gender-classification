"""Where the models and the user's data live."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def project_root() -> Path:
    """Folder holding the model files: the source tree, or the folder of a packaged .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Folder holding log.json and captured_images/. AGE_GENDER_DATA_DIR overrides it (used for demos and tests)."""
    override = os.environ.get("AGE_GENDER_DATA_DIR")
    return Path(override).expanduser().resolve() if override else project_root()


def log_file() -> Path:
    return data_dir() / "log.json"


def images_dir() -> Path:
    return data_dir() / "captured_images"


def model_file(name: str) -> str:
    return str(project_root() / name)
