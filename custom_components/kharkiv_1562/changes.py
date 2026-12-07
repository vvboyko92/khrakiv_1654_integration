"""Pure-Python notice transition logic. No Home Assistant dependency.

Changes describe announcements, not measured electricity supply.
"""
from __future__ import annotations

from datetime import datetime

SIGNIFICANT_FIELDS = (
    "start", "end", "modified", "kind", "title", "description",
    "category", "performer", "end_is_estimated",
)


def phase(notice: dict, now: datetime) -> str:
    """Return notice phase using timezone-aware ISO timestamps."""
    if datetime.fromisoformat(notice["end"]) <= now:
        return "finished"
    if datetime.fromisoformat(notice["start"]) <= now:
        return "active"
    return "upcoming"


class ChangeTracker:
    """Compare the previous successful poll with the new one.

    First poll establishes a baseline without sending Telegram alerts.
    Only currently active and future notices are stored. A vanished notice
    is never assumed to mean electricity has returned.
    """

    def __init__(self) -> None:
        self._previous: dict[str, dict] | None = None

    def update(self, notices: list[dict], now: datetime) -> list[dict]:
        # Keep all returned notices for recognizing an early adjusted end.
        all_current = {n["id"]: n for n in notices}
        current = {
            n["id"]: {"notice": n, "phase": phase(n, now)}
            for n in notices
            if phase(n, now) != "finished"
        }
        previous = self._previous
        self._previous = current
        if previous is None:
            return []

        changes: list[dict] = []
        for notice_id in sorted(previous.keys() | current.keys(), key=str):
            old = previous.get(notice_id)
            new = current.get(notice_id)
            if old is None:
                kind = "started" if new["phase"] == "active" else "announced"
            elif new is None:
                posted = all_current.get(notice_id)
                kind = (
                    "finished"
                    if (posted is not None and phase(posted, now) == "finished")
                    or datetime.fromisoformat(old["notice"]["end"]) <= now
                    else "removed"
                )
            elif old["phase"] == "upcoming" and new["phase"] == "active":
                kind = "started"
            elif any(old["notice"].get(key) != new["notice"].get(key)
                     for key in SIGNIFICANT_FIELDS):
                kind = "updated"
            else:
                continue

            notice = new["notice"] if new else all_current.get(notice_id, old["notice"])
            changes.append({
                "type": kind,
                "notice": dict(notice),
                "old_start": old["notice"]["start"] if old else None,
                "old_end": old["notice"]["end"] if old else None,
            })
        return changes
