"""Reading and writing log.json, the record of every captured image."""
from __future__ import annotations

import json
import threading
from collections import Counter
from dataclasses import dataclass

from ..constants import AGE_BUCKETS, GENDERS
from ..paths import log_file
from ..types import LogEntry

_write_lock = threading.Lock()


def load_entries() -> list[LogEntry]:
    """All log rows in file order. A missing or empty file is an empty log."""
    try:
        raw = json.loads(log_file().read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return [LogEntry.from_dict(item) for item in raw] if isinstance(raw, list) else []


def append_entry(entry: LogEntry) -> None:
    with _write_lock:
        path = log_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            rows = []
        rows.append(entry.to_dict())
        path.write_text(json.dumps(rows, indent=4), encoding="utf-8")


def unique_dates(entries: list[LogEntry]) -> list[str]:
    return sorted({e.date for e in entries if e.date})


def known_ages(entries: list[LogEntry]) -> list[str]:
    """The model's own bands, plus any older band still present in the log."""
    extra = sorted({e.age for e in entries if e.age and e.age not in AGE_BUCKETS})
    return [*AGE_BUCKETS, *extra]


def filter_entries(entries: list[LogEntry], date: str = "All", age: str = "All", gender: str = "All") -> list[LogEntry]:
    return [
        e for e in entries
        if (date == "All" or e.date == date) and (age == "All" or e.age == age)
        and (gender == "All" or e.gender.lower() == gender.lower())
    ]


@dataclass(frozen=True)
class Summary:
    total: int
    by_age: dict[str, int]
    by_gender: dict[str, int]
    by_hour: dict[int, int]

    @property
    def top_age(self) -> str:
        return max(self.by_age, key=lambda a: self.by_age[a]) if self.total else "-"


def summarise(entries: list[LogEntry]) -> Summary:
    """Counts per age band and gender.

    Older log rows can hold a band the current model no longer produces (the repository's own
    log has a `41-50`). Those are kept rather than dropped, so the totals on a page always add
    up to the number of captures.
    """
    ages, genders = Counter(e.age for e in entries), Counter(e.gender for e in entries)
    hours = Counter(e.timestamp.hour for e in entries)
    by_age = {a: ages.get(a, 0) for a in AGE_BUCKETS}
    by_age.update({a: n for a, n in sorted(ages.items()) if a and a not in by_age})
    return Summary(
        total=len(entries),
        by_age=by_age,
        by_gender={g: genders.get(g, 0) for g in GENDERS},
        by_hour={h: hours.get(h, 0) for h in range(24)},
    )
