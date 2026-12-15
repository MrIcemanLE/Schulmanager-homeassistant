"""Sick notes (Krankmeldungen) of a student."""

from collections.abc import Iterable
from datetime import date
from typing import Any

SOURCE_LABELS = {"Parent": "Eltern", "Student": "Schüler", "Internal": "Schule"}


def _iso_date(value: Any) -> str | None:
    """Return the day of a date or timestamp string, None if it is not one."""
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def group_sick_notes(
    raw_notes: Iterable[dict[str, Any]], student_ids: Iterable[str]
) -> dict[str, list[dict[str, Any]]]:
    """Return the sick notes per student, newest first.

    Every student gets a list, also an empty one, because the answer covers the
    whole account. The comment is left out, as nothing needs it.
    """
    grouped: dict[str, list[dict[str, Any]]] = {str(sid): [] for sid in student_ids}
    for raw in raw_notes:
        sid = str(raw.get("studentId"))
        start = _iso_date(raw.get("startDate"))
        if sid not in grouped or start is None:
            continue
        # A note without an end covers only its first day
        end = _iso_date(raw.get("endDate")) or start
        grouped[sid].append(
            {
                "start_date": start,
                "end_date": max(start, end),
                "start_time": str(raw["startTime"])[:5]
                if raw.get("startTime")
                else None,
                # The school confirmed receiving the excuse
                "excused": raw.get("handedInCertificate") is not None,
                "source": raw.get("source"),
            }
        )
    for notes in grouped.values():
        notes.sort(
            key=lambda note: (note["start_date"], note["end_date"]), reverse=True
        )
    return grouped


def current_sick_note(
    notes: Iterable[dict[str, Any]], today: date
) -> dict[str, Any] | None:
    """Return the note that covers the day, if any."""
    day = today.isoformat()
    return next(
        (note for note in notes if note["start_date"] <= day <= note["end_date"]),
        None,
    )


def source_label(source: str | None) -> str | None:
    """Return who reported the sick note, in German."""
    return SOURCE_LABELS.get(source, source) if source else None
