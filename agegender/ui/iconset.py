"""The interface icons.

One vector set at one stroke weight: Lucide (ISC licence, see `assets/LICENSE-lucide.txt`),
24x24, 2px round-capped strokes. Each file is drawn with `currentColor`, so a tinted copy is
written once per colour and handed to Qt as SVG; Qt then renders it at whatever device pixel
ratio the screen has, which keeps it sharp on a retina display without second copies of the art.

Every icon in the interface comes from here. Nothing uses a bitmap glyph, an icon font or an emoji.
"""
from __future__ import annotations

import tempfile
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon

SOURCE = Path(__file__).resolve().parent / "assets" / "icons"
_CACHE = Path(tempfile.gettempdir()) / "agegender-icons"


@lru_cache(maxsize=512)
def path(name: str, color: str) -> str:
    """Absolute path to a copy of `name` stroked in `color`. Usable in QSS `image: url(...)`."""
    _CACHE.mkdir(parents=True, exist_ok=True)
    target = _CACHE / f"{name}-{color.lstrip('#')}.svg"
    if not target.exists():
        source = SOURCE / f"{name}.svg"
        if not source.exists():
            raise FileNotFoundError(f"no icon named {name!r} in {SOURCE}")
        target.write_text(source.read_text(encoding="utf-8").replace("currentColor", color), encoding="utf-8")
    return target.as_posix()


def icon(name: str, color: str, *, on: str | None = None, disabled: str | None = None) -> QIcon:
    """An icon tinted `color`, optionally with its own colour while checked or disabled."""
    result = QIcon()
    result.addFile(path(name, color), QSize(24, 24), QIcon.Mode.Normal, QIcon.State.Off)
    result.addFile(path(name, on or color), QSize(24, 24), QIcon.Mode.Normal, QIcon.State.On)
    result.addFile(path(name, on or color), QSize(24, 24), QIcon.Mode.Active, QIcon.State.On)
    if disabled:
        for state in (QIcon.State.Off, QIcon.State.On):
            result.addFile(path(name, disabled), QSize(24, 24), QIcon.Mode.Disabled, state)
    return result
