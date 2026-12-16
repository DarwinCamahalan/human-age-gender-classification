"""Light and dark themes. Black sidebar, red face box and the blue/magenta gender colours come from the original app.

Every pair of colours used for text, for an icon or for the boundary of a control is measured
against WCAG 2.1 AA: 4.5:1 for body text, 3:1 for large text and for control boundaries.
`REPORT/_tools/contrast.py` reads the constants below and prints the table.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, QSettings, Signal

from . import iconset
from .colour import blend, readable


@dataclass(frozen=True)
class Palette:
    name: str
    window: str
    surface: str
    surface_alt: str
    border: str  # hairline between panels: decoration, not a control boundary
    control: str  # boundary of an interactive control, 3:1 against window and surface
    text: str
    muted: str
    ink: str  # primary button background
    ink_text: str
    focus: str
    danger: str
    success: str
    video_bg: str
    sidebar: str = "#000000"
    sidebar_text: str = "#ffffff"
    sidebar_muted: str = "#c4c4c4"
    sidebar_active: str = "#ffffff"
    sidebar_active_text: str = "#000000"


LIGHT = Palette(
    name="light", window="#f2f2ef", surface="#ffffff", surface_alt="#ebebe7", border="#d8d8d2", control="#8a8a85",
    text="#161616", muted="#5e5e58", ink="#000000", ink_text="#ffffff", focus="#0a6fd6", danger="#c81c23",
    success="#048a01", video_bg="#14181d",
)
DARK = Palette(
    name="dark", window="#0e0e0e", surface="#171717", surface_alt="#222222", border="#303030", control="#6b6b6b",
    text="#ededed", muted="#a0a0a0", ink="#ffffff", ink_text="#000000", focus="#4aa3ff", danger="#ff7a7e",
    success="#2fb52b", video_bg="#0a0c0f", sidebar="#000000", sidebar_active="#ffffff", sidebar_active_text="#000000",
)

# Fixed colours. The sidebar is black under both themes, and a video overlay always sits on a
# dark frame or on its own plate, so these do not change with the theme.
SIDEBAR_BORDER = "#666666"
STOP_BG = "#cc2229"  # the red Stop button
STOP_TEXT = "#ffffff"
CAPTURE_TOAST_BG = "#048a01"  # the green of the original capture notification
CAPTURE_TOAST_TEXT = "#ffffff"
ON_VIDEO = "#f1f1f1"
ON_VIDEO_MUTED = "#b7bfc8"
OVERLAY_ALPHA = 0.82  # black plate behind a detection label or a badge
FACE_BOX_LIGHT = "#ff5056"  # the red box of the original, on the live preview


def overlay_plate(p: Palette) -> str:
    """The flattened colour of the black plate drawn behind overlay text."""
    return blend("#000000", p.video_bg, OVERLAY_ALPHA)


def face_box(p: Palette) -> str:
    return p.danger if p.name == "dark" else FACE_BOX_LIGHT


def gender_text(gender: str, p: Palette) -> str:
    """The gender colour, shaded until it is readable as table text on this theme.

    Measured against the alternate row, which is the harder of the two row colours in
    both themes, so the result also clears the plain row.
    """
    from ..constants import GENDER_COLORS  # imported here so the theme has no import cycle
    return readable(GENDER_COLORS.get(gender, p.text), p.surface_alt, 4.5)


def build_qss(p: Palette) -> str:
    chevron = iconset.path("chevron-down", p.muted)
    up = iconset.path("chevron-up", p.muted)
    check = iconset.path("check", p.ink_text)
    return f"""
* {{ font-size: 13px; }}
QMainWindow, QWidget#root, QWidget#page {{ background: {p.window}; }}
QLabel {{ color: {p.text}; background: transparent; }}
QLabel#title {{ font-size: 22px; font-weight: 600; }}
QLabel#cardTitle {{ font-size: 14px; font-weight: 600; }}
QLabel#muted {{ color: {p.muted}; }}
QLabel#kpi {{ font-size: 28px; font-weight: 600; }}
QLabel#eyebrow {{ color: {p.muted}; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
QFrame#card {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 8px; }}
QFrame#thumb {{ background: {p.surface}; border: 1px solid {p.control}; border-radius: 8px; }}
QFrame#thumb:hover {{ border-color: {p.text}; }}
QFrame#thumb:focus {{ border: 2px solid {p.focus}; }}
QFrame#empty {{ background: transparent; border: 1px dashed {p.control}; border-radius: 8px; }}
QFrame#toolbar {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 8px; }}

QFrame#sidebar {{ background: {p.sidebar}; }}
QLabel#brand {{ color: {p.sidebar_text}; font-size: 15px; font-weight: 600; }}
QLabel#brandSub {{ color: {p.sidebar_muted}; font-size: 11px; }}
QPushButton#nav {{ background: transparent; color: {p.sidebar_text}; border: 2px solid transparent; border-radius: 6px;
    text-align: left; padding: 9px 12px; font-size: 14px; }}
QPushButton#nav:hover {{ background: #262626; }}
QPushButton#nav:checked {{ background: {p.sidebar_active}; color: {p.sidebar_active_text}; font-weight: 600; }}
QPushButton#nav:focus {{ border-color: #4aa3ff; }}
QPushButton#themeToggle {{ background: transparent; color: {p.sidebar_text}; border: 1px solid {SIDEBAR_BORDER};
    border-radius: 6px; padding: 7px 10px; text-align: left; }}
QPushButton#themeToggle:hover {{ background: #262626; }}
QPushButton#themeToggle:focus {{ border: 2px solid #4aa3ff; padding: 6px 9px; }}

QPushButton {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.control}; border-radius: 6px; padding: 7px 14px; }}
QPushButton:hover {{ background: {p.surface_alt}; }}
QPushButton:pressed {{ background: {p.border}; }}
QPushButton:focus {{ border: 2px solid {p.focus}; padding: 6px 13px; }}
QPushButton:disabled {{ color: {p.muted}; background: {p.window}; border-color: {p.border}; }}
QPushButton#primary {{ background: {p.ink}; color: {p.ink_text}; border-color: {p.ink}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {p.ink}; border-color: {p.focus}; }}
QPushButton#primary:disabled {{ background: {p.surface_alt}; color: {p.muted}; border-color: {p.control}; }}
QPushButton#stop {{ background: {STOP_BG}; color: {STOP_TEXT}; border-color: {STOP_BG}; font-weight: 600; }}
QPushButton#stop:hover {{ border-color: {p.focus}; }}
QPushButton#segment {{ border-radius: 0; margin: 0; padding: 6px 14px; border-right-width: 0; }}
QPushButton#segment:checked {{ background: {p.ink}; color: {p.ink_text}; border-color: {p.ink}; font-weight: 600; }}
QPushButton#segmentFirst {{ border-top-right-radius: 0; border-bottom-right-radius: 0; border-right-width: 0; padding: 6px 14px; }}
QPushButton#segmentLast {{ border-top-left-radius: 0; border-bottom-left-radius: 0; padding: 6px 14px; }}
QPushButton#segmentFirst:checked, QPushButton#segmentLast:checked {{ background: {p.ink}; color: {p.ink_text};
    border-color: {p.ink}; font-weight: 600; }}

QComboBox {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.control}; border-radius: 6px;
    padding: 6px 28px 6px 10px; min-height: 18px; }}
QComboBox:hover {{ background: {p.surface_alt}; }}
QComboBox:focus {{ border: 2px solid {p.focus}; padding: 5px 27px 5px 9px; }}
QComboBox:disabled {{ color: {p.muted}; border-color: {p.border}; }}
QComboBox::drop-down {{ border: none; width: 24px; subcontrol-origin: padding; subcontrol-position: center right; }}
QComboBox::down-arrow {{ image: url({chevron}); width: 13px; height: 13px; }}
QComboBox QAbstractItemView {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.control};
    selection-background-color: {p.ink}; selection-color: {p.ink_text}; padding: 4px; }}
QLineEdit, QSpinBox {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.control}; border-radius: 6px; padding: 6px 10px; }}
QLineEdit:focus, QSpinBox:focus {{ border: 2px solid {p.focus}; padding: 5px 9px; }}
QLineEdit {{ selection-background-color: {p.ink}; selection-color: {p.ink_text}; }}
QCheckBox {{ color: {p.text}; spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {p.control}; border-radius: 4px; background: {p.surface}; }}
QCheckBox::indicator:checked {{ background: {p.ink}; border-color: {p.ink}; image: url({check}); }}
QCheckBox:focus {{ color: {p.focus}; }}
QCheckBox::indicator:focus {{ border: 2px solid {p.focus}; }}
QSpinBox {{ padding-right: 22px; }}
QSpinBox::up-button, QSpinBox::down-button {{ subcontrol-origin: border; width: 20px; border: none; background: transparent; }}
QSpinBox::up-button {{ subcontrol-position: top right; }}
QSpinBox::down-button {{ subcontrol-position: bottom right; }}
QSpinBox::up-arrow {{ image: url({up}); width: 11px; height: 11px; }}
QSpinBox::down-arrow {{ image: url({chevron}); width: 11px; height: 11px; }}

QTableView {{ background: {p.surface}; alternate-background-color: {p.surface_alt}; color: {p.text};
    border: 1px solid {p.control}; border-radius: 8px; gridline-color: transparent;
    selection-background-color: {p.ink}; selection-color: {p.ink_text}; }}
QTableView::item {{ padding: 6px 10px; border: none; }}
QTableView:focus {{ border: 2px solid {p.focus}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: {p.surface}; color: {p.muted}; border: none; border-bottom: 1px solid {p.control};
    padding: 9px 10px; font-weight: 600; }}
QHeaderView::section:focus {{ border: 2px solid {p.focus}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea:focus {{ border: 2px solid {p.focus}; border-radius: 6px; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.control}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.text}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar:horizontal {{ height: 0; }}
QDialog {{ background: {p.surface}; }}
QMessageBox {{ background: {p.surface}; }}
QToolTip {{ background: {p.ink}; color: {p.ink_text}; border: 1px solid {p.control}; padding: 4px 8px; }}
"""


class ThemeManager(QObject):
    """Holds the current palette and tells painted widgets when it changes."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._settings = QSettings("DarwinCamahalan", "HumanAgeGenderClassification")
        self.palette = DARK if self._settings.value("theme", "light") == "dark" else LIGHT

    @property
    def is_dark(self) -> bool:
        return self.palette is DARK

    def toggle(self) -> None:
        self.palette = LIGHT if self.is_dark else DARK
        self._settings.setValue("theme", self.palette.name)
        self.changed.emit()

    def stylesheet(self) -> str:
        return build_qss(self.palette)

    # icon helpers, so no widget has to know where the vector files live
    def icon(self, name: str, *, color: str | None = None, on: str | None = None, disabled: str | None = None):
        return iconset.icon(name, color or self.palette.text, on=on, disabled=disabled)

    def sidebar_icon(self, name: str):
        return iconset.icon(name, self.palette.sidebar_text, on=self.palette.sidebar_active_text,
                            disabled=self.palette.sidebar_muted)


theme = ThemeManager()
