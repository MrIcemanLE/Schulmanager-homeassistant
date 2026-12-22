"""Calendar platform for Schulmanager integration."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, cast

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .classbook import flatten_entries
from .const import (
    OPT_ENABLE_SCHEDULE,
    OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT,
    OPT_SCHEDULE_HIGHLIGHT,
)
from .coordinator import SchulmanagerCoordinator
from .lesson_info import normalize_hour, student_group_ids
from .privacy import get_logger
from .sick_notes import source_label
from .source_calendars import KIND_EXAMS, KIND_SCHOOL_EVENTS, SourceCalendars
from .util import normalize_student_slug, person_device_info

_LOGGER = get_logger(__name__)

# Coordinator-based, no requests per entity
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Schulmanager calendar entities."""
    runtime = entry.runtime_data or {}
    coord: SchulmanagerCoordinator | None = runtime.get("coordinator")
    client = runtime.get("client")
    if coord is None or client is None:
        missing = [n for n, v in {"coordinator": coord, "client": client}.items() if v is None]
        _LOGGER.warning(
            "Runtime data incomplete for entry %s: missing %s; skipping calendar setup",
            entry.entry_id,
            ", ".join(missing),
        )
        return
    entities: list[CalendarEntity] = []
    sources: SourceCalendars | None = runtime.get("source_calendars")

    opts = dict(entry.options or {})
    enable_schedule = bool(opts.get(OPT_ENABLE_SCHEDULE, True))
    schedule_highlight = bool(opts.get(OPT_SCHEDULE_HIGHLIGHT, True))
    hide_cancelled_no_highlight = bool(
        opts.get(OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT, False)
    )

    try:
        students = client.get_all_students()
    except Exception as err:
        _LOGGER.exception("Failed to load students for calendar: %s", err)
        return

    for st in students:
        if not isinstance(st, dict):
            _LOGGER.debug("Skip non-dict student entry: %r", st)
            continue
        sid = st.get("id")
        name = st.get("name")
        if not sid or not name:
            _LOGGER.debug("Skip student with missing id/name: %r", st)
            continue
        slug = normalize_student_slug(name)
        # Exams calendars
        entities.append(ExamsCalendar(client, coord, sid, name, slug, sources))
        entities.append(SchoolEventsCalendar(client, coord, sid, name, slug, sources))
        # Only present if enabled and the school offers the module
        if sid in (coord.data or {}).get("classbook", {}):
            entities.append(ClassbookCalendar(client, coord, sid, name, slug))
        if sid in (coord.data or {}).get("sick_notes", {}):
            entities.append(SickNoteCalendar(client, coord, sid, name, slug))
        # Schedule calendar (optional)
        if enable_schedule:
            entities.append(
                ScheduleCalendar(
                    client, coord, sid, name, slug, schedule_highlight, hide_cancelled_no_highlight
                )
            )

    # Teachers only get their own timetable
    if enable_schedule:
        entities.extend(
            ScheduleCalendar(
                client,
                coord,
                teacher["id"],
                teacher["name"],
                normalize_student_slug(teacher["name"]),
                schedule_highlight,
                hide_cancelled_no_highlight,
            )
            for teacher in client.get_all_teachers()
        )

    async_add_entities(entities)


class ExamCalendarBase(CoordinatorEntity[SchulmanagerCoordinator], CalendarEntity):
    """Base calendar entity for student exams."""

    _attr_has_entity_name = True
    # Exam data of the student; a failed fetch leaves it out
    _data_key = "exams"
    # Kind of the read-only source calendar whose events are added
    _source_kind: str | None = None

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
        unique_suffix: str,
        name_suffix: str,
        icon: str,
        sources: SourceCalendars | None = None,
    ) -> None:
        """Initialize the calendar entity."""
        super().__init__(coordinator)
        self.hub = client
        self._sources = sources
        self.student_id = student_id
        self.student_name = student_name
        # Stable unique ID, scoped to this config entry so the same student
        # appearing in another entry does not collide with it.
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"schulmanager_{entry_id}_{self.student_id}_{unique_suffix}"
        # German on purpose: a translation_key would give new German installs
        # English entity_ids, which dashboards and stundenplan-suite look up
        self._attr_name = name_suffix
        self._attr_icon = icon

    def _matches_exam(self, exam: dict[str, Any]) -> bool:
        """Return True if an exam entry belongs to this calendar."""
        return True

    def _iter_exam_items(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Filter exam items for this calendar."""
        items = data.get("exams", {}).get(self.student_id, [])
        return [exam for exam in items if self._matches_exam(exam)]

    def _parse_exam_date(self, exam: dict[str, Any]) -> datetime | None:
        """Parse the exam date into a local date."""
        exam_date = exam.get("date")
        if not exam_date:
            return None

        try:
            if "T" in exam_date:
                return datetime.fromisoformat(exam_date)
            return datetime.fromisoformat(exam_date)
        except (ValueError, TypeError):
            try:
                return datetime.strptime(exam_date, "%Y-%m-%d")
            except (ValueError, TypeError):
                return None

    def _exam_times(self, exam: dict[str, Any]) -> tuple[datetime, datetime] | None:
        """Return start/end times for an exam event."""
        parsed = self._parse_exam_date(exam)
        if not parsed:
            return None
        date_str = parsed.date().isoformat()

        # Create start time based on class hour if available
        if "startClassHour" in exam:
            try:
                hour_from = exam["startClassHour"].get("from", "08:00:00")
                hour_until = exam["startClassHour"].get("until", "09:00:00")

                start_time = datetime.strptime(
                    f"{date_str} {hour_from}", "%Y-%m-%d %H:%M:%S"
                )
                end_time = datetime.strptime(
                    f"{date_str} {hour_until}", "%Y-%m-%d %H:%M:%S"
                )

                # Make timezone aware
                start_time = dt_util.as_local(start_time)
                end_time = dt_util.as_local(end_time)
                return start_time, end_time
            except (ValueError, TypeError):
                pass

        # All-day event fallback
        start_time = dt_util.start_of_local_day(parsed.date())
        end_time = start_time + timedelta(days=1)
        return start_time, end_time

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming exam event."""
        data = cast(dict[str, Any], self.coordinator.data)
        items = self._iter_exam_items(data)
        now = dt_util.now()
        next_exam: tuple[datetime, datetime, dict[str, Any]] | None = None

        for exam in items:
            times = self._exam_times(exam)
            if not times:
                continue
            start_time, end_time = times

            # Pick the earliest exam that has not ended yet. The API order is not chronological; on equal start the API order is kept.
            if end_time >= now and (next_exam is None or start_time < next_exam[0]):
                next_exam = (start_time, end_time, exam)

        candidates = [
            event for event in self._source_events() if event.end_datetime_local >= now
        ]
        if next_exam is not None:
            start_time, end_time, exam = next_exam
            # First, so it wins over an own event with the same start
            candidates.insert(
                0,
                CalendarEvent(
                    start=start_time,
                    end=end_time,
                    summary=self._generate_exam_summary(exam),
                    description=self._generate_exam_description(exam),
                ),
            )
        if not candidates:
            return None
        return min(candidates, key=lambda event: event.start_datetime_local)

    def _source_events(self) -> list[CalendarEvent]:
        """Return the events of the student's source calendar for this calendar."""
        if self._sources is None or self._source_kind is None:
            return []
        return [
            event.as_calendar_event()
            for event in self._sources.events(self.student_id, self._source_kind)
        ]

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Get events in a specific date range."""
        data = cast(dict[str, Any], self.coordinator.data)
        items = self._iter_exam_items(data)
        out: list[CalendarEvent] = []

        for exam in items:
            times = self._exam_times(exam)
            if not times:
                continue
            start_time, end_time = times

            # Check if event is in requested range
            if end_time < start_date or start_time > end_date:
                continue

            # Generate summary with type and subject
            summary = self._generate_exam_summary(exam)
            description = self._generate_exam_description(exam)

            out.append(
                CalendarEvent(
                    start=start_time,
                    end=end_time,
                    summary=summary,
                    description=description,
                )
            )

        out.extend(
            event
            for event in self._source_events()
            if event.end_datetime_local > start_date
            and event.start_datetime_local < end_date
        )
        out.sort(key=lambda event: event.start_datetime_local)

        return out

    def _generate_exam_summary(self, exam: dict) -> str:
        """Generate summary text for exam event."""
        t = exam.get("type") or {}
        s = exam.get("subject") or {}
        exam_type = t.get("name", "Prüfung")
        subject_name = s.get("abbreviation") or s.get("name") or "Unbekanntes Fach"
        return f"{exam_type} {subject_name}"

    def _generate_exam_description(self, exam: dict) -> str:
        """Generate description text for exam event."""
        parts: list[str] = []

        s = exam.get("subject") or {}
        t = exam.get("type") or {}

        subj_name = s.get("name")
        if subj_name:
            parts.append(f"Fach: {subj_name}")

        type_name = t.get("name")
        if type_name:
            type_info = type_name
            tcolor = t.get("color")
            if tcolor:
                type_info += f" ({tcolor})"
            parts.append(f"Art: {type_info}")

        comment = exam.get("comment")
        if comment:
            parts.append(f"Thema: {comment}")

        hour_info = exam.get("startClassHour") or {}
        number = normalize_hour(hour_info.get("number"))
        if number:
            time_info = f"Stunde {number}"
            hour_from = hour_info.get("from")
            hour_until = hour_info.get("until")
            if hour_from and hour_until:
                time_info += f" ({str(hour_from)[:5]} - {str(hour_until)[:5]})"
            parts.append(f"Zeit: {time_info}")

        return "\n".join(parts)

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return person_device_info(self.student_id, self.student_name)

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        if not super().available:
            return False
        if self.coordinator.has_student_data(self._data_key, self.student_id):
            return True
        # Own events still show while the school's data is missing
        return (
            self._sources is not None
            and self._source_kind is not None
            and self._sources.has_source(self.student_id, self._source_kind)
        )


class ExamsCalendar(ExamCalendarBase):
    """Calendar entity for student exams."""

    _source_kind = KIND_EXAMS

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
        sources: SourceCalendars | None = None,
    ) -> None:
        """Initialize the calendar entity."""
        super().__init__(
            client,
            coordinator,
            student_id,
            student_name,
            slug,
            unique_suffix="exams",
            name_suffix="Arbeiten",
            icon="mdi:book-education",
            sources=sources,
        )

    def _matches_exam(self, exam: dict[str, Any]) -> bool:
        """Return True for regular exams only."""
        return not bool(exam.get("_isCalendarEvent"))


class SchoolEventsCalendar(ExamCalendarBase):
    """Calendar entity for school-wide events."""

    _source_kind = KIND_SCHOOL_EVENTS

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
        sources: SourceCalendars | None = None,
    ) -> None:
        """Initialize the calendar entity."""
        super().__init__(
            client,
            coordinator,
            student_id,
            student_name,
            slug,
            unique_suffix="school_events",
            name_suffix="Schultermine",
            icon="mdi:calendar-star",
            sources=sources,
        )

    def _matches_exam(self, exam: dict[str, Any]) -> bool:
        """Return True for block exams only."""
        return bool(exam.get("_isCalendarEvent"))

    def _generate_exam_summary(self, exam: dict) -> str:
        """Generate summary text for school-wide events."""
        subject = exam.get("subject", {}) or {}
        summary = exam.get("subjectText") or subject.get("name") or "Schultermin"
        return str(summary)

    def _generate_exam_description(self, exam: dict) -> str:
        """Generate description text for school-wide events."""
        description_parts = []

        if exam.get("comment"):
            description_parts.append(f"Beschreibung: {exam['comment']}")

        if "startClassHour" in exam:
            hour_info = exam["startClassHour"]
            if number := normalize_hour(hour_info.get("number")):
                time_info = f"Stunde {number}"
                if "from" in hour_info and "until" in hour_info:
                    time_info += (
                        f" ({hour_info['from'][:5]} - {hour_info['until'][:5]})"
                    )
                description_parts.append(f"Zeit: {time_info}")

        if not description_parts:
            return "Schulweiter Termin"
        return "\n".join(description_parts)


class ClassbookCalendar(ExamCalendarBase):
    """Calendar entity for class book entries, as all-day events."""

    _data_key = "classbook"

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
    ) -> None:
        """Initialize the calendar entity."""
        super().__init__(
            client,
            coordinator,
            student_id,
            student_name,
            slug,
            unique_suffix="classbook",
            name_suffix="Klassenbuch",
            icon="mdi:book-alert-outline",
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Return no current event, so the logbook of this calendar only shows entries."""
        return None

    def _iter_exam_items(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the entries of this student."""
        return flatten_entries((data.get("classbook") or {}).get(self.student_id) or [])

    def _generate_exam_summary(self, exam: dict) -> str:
        """Generate summary text for a class book entry."""
        return " ".join(x for x in (exam["type"], exam["subject_abbreviation"]) if x)

    def _generate_exam_description(self, exam: dict) -> str:
        """Generate description text for a class book entry."""
        parts = [
            f"{label}: {exam[field]}"
            for label, field in (("Fach", "subject"), ("Lehrkraft", "teacher"))
            if exam[field]
        ]
        if exam["text"]:
            parts.append(exam["text"])
        return "\n".join(parts)


class SickNoteCalendar(ExamCalendarBase):
    """Calendar entity for sick notes, as all-day events over their whole period."""

    _data_key = "sick_notes"

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
    ) -> None:
        """Initialize the calendar entity."""
        super().__init__(
            client,
            coordinator,
            student_id,
            student_name,
            slug,
            unique_suffix="sick_notes",
            name_suffix="Krankmeldungen",
            icon="mdi:emoticon-sick-outline",
        )

    def _iter_exam_items(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the sick notes of this student."""
        return (data.get("sick_notes") or {}).get(self.student_id) or []

    @staticmethod
    def _days(note: dict[str, Any]) -> tuple[date, date]:
        """Return the first day and the day after the last (the calendar's end is exclusive)."""
        return (
            date.fromisoformat(note["start_date"]),
            date.fromisoformat(note["end_date"]) + timedelta(days=1),
        )

    def _to_event(self, note: dict[str, Any]) -> CalendarEvent:
        start, end = self._days(note)
        return CalendarEvent(
            start=start,
            end=end,
            summary="Krankmeldung",
            description=self._generate_exam_description(note),
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Return the sick note of today, else the next one."""
        today = dt_util.now().date()
        upcoming = [
            note
            for note in self._iter_exam_items(cast(dict[str, Any], self.coordinator.data))
            if self._days(note)[1] > today
        ]
        if not upcoming:
            return None
        return self._to_event(min(upcoming, key=lambda note: self._days(note)[0]))

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Get the sick notes that overlap a date range."""
        data = cast(dict[str, Any], self.coordinator.data)
        events = [
            self._to_event(note)
            for note in self._iter_exam_items(data)
            if dt_util.start_of_local_day(self._days(note)[1]) > start_date
            and dt_util.start_of_local_day(self._days(note)[0]) < end_date
        ]
        events.sort(key=lambda event: event.start)
        return events

    def _generate_exam_description(self, exam: dict) -> str:
        """Generate description text for a sick note."""
        parts = []
        if exam["start_time"]:
            parts.append(f"Ab: {exam['start_time']} Uhr")
        parts.append(f"Entschuldigung: {'eingereicht' if exam['excused'] else 'offen'}")
        if reporter := source_label(exam["source"]):
            parts.append(f"Gemeldet von: {reporter}")
        return "\n".join(parts)


class ScheduleCalendar(CoordinatorEntity[SchulmanagerCoordinator], CalendarEntity):
    """Calendar entity for student schedule lessons."""

    _attr_has_entity_name = True

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
        highlight: bool,
        hide_cancelled_no_highlight: bool,
    ) -> None:
        """Initialize the schedule calendar entity."""
        super().__init__(coordinator)
        self.hub = client
        self.student_id = student_id
        self.student_name = student_name
        # Stable unique ID, scoped to this config entry so the same student
        # appearing in another entry does not collide with it.
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"schulmanager_{entry_id}_{self.student_id}_schedule"
        # German on purpose, see ExamCalendarBase
        self._attr_name = "Stundenplan"
        self._attr_icon = "mdi:calendar-school"
        self._attr_device_info = person_device_info(student_id, student_name)
        self.highlight = highlight
        self.hide_cancelled_no_highlight = hide_cancelled_no_highlight

    @property
    def available(self) -> bool:
        """Return availability based on coordinator state."""
        return super().available and self.coordinator.has_student_data(
            "schedule", self.student_id
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming schedule event (lesson)."""
        data = cast(dict[str, Any], self.coordinator.data)
        week = (data.get("schedule", {}) or {}).get(self.student_id, {}).get("week", {})
        now = dt_util.now()
        next_evt: CalendarEvent | None = None

        for date_str, lessons in week.items():
            for evt in self._iter_events_for_day(date_str, lessons):
                if evt.end >= now and (next_evt is None or evt.start < next_evt.start):
                    next_evt = evt
        return next_evt

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Return schedule events within a date range from the current week payload."""
        data = cast(dict[str, Any], self.coordinator.data)
        week = (data.get("schedule", {}) or {}).get(self.student_id, {}).get("week", {})
        events: list[CalendarEvent] = [
            evt
            for date_str, lessons in week.items()
            for evt in self._iter_events_for_day(date_str, lessons)
            if not (evt.end < start_date or evt.start > end_date)
        ]
        return events

    def _iter_events_for_day(self, date_str: str, lessons: list[dict]) -> list[CalendarEvent]:
        """Build CalendarEvent list for a given date and list of lessons with de-duplication.

        If a cancelled lesson and a replacement (substitution/special) occur for the
        same hour, only create the replacement event and mention the cancelled lesson
        in the description to avoid duplicates. Parallel lessons of other groups
        (e.g. upper-school courses) stay separate events.
        """
        out: list[CalendarEvent] = []

        # Group lessons by class hour number if available, else keep separate
        groups: dict[str, list[dict]] = {}
        for i, lesson in enumerate(lessons):
            ch = (lesson.get("classHour") or {})
            num = normalize_hour(ch.get("number"))
            key = num or f"idx_{i}"
            groups.setdefault(key, []).append(lesson)

        # Helper to format original (cancelled) info
        def original_info(canc: dict) -> str:
            orig = ""
            originals = canc.get("originalLessons") or []
            if originals:
                o = originals[0]
                s = (o.get("subject") or {})
                subj = s.get("abbreviation") or s.get("name") or ""
                tlist = o.get("teachers") or []
                teacher = ""
                if tlist:
                    teacher = tlist[0].get("abbreviation", "") or ""
                rname = (o.get("room") or {}).get("name", "")
                parts = [p for p in [subj, f"({teacher})" if teacher else "", f"in {rname}" if rname else ""] if p]
                orig = " ".join(parts)
            return orig

        for items in groups.values():
            cancelled = [itm for itm in items if itm.get("type") == "cancelledLesson"]
            active = [itm for itm in items if itm.get("type") != "cancelledLesson"]

            replaced: dict[int, dict] = {}
            unmatched: list[dict] = []
            for canc in cancelled:
                target = self._replacement_index(canc, active)
                if target is None or target in replaced:
                    unmatched.append(canc)
                else:
                    replaced[target] = canc

            for index, lesson in enumerate(active):
                start_dt, end_dt = self._lesson_times(date_str, lesson)
                summary, description = self._lesson_texts(lesson)
                # Append info about cancelled original if present
                if index in replaced:
                    oi = original_info(replaced[index])
                    if oi:
                        description = (description + "\n" if description else "") + f"Ursprünglich: {oi}"
                out.append(
                    CalendarEvent(start=start_dt, end=end_dt, summary=summary, description=description)
                )

            if (not self.highlight) and self.hide_cancelled_no_highlight:
                continue
            for canc in unmatched:
                start_dt, end_dt = self._lesson_times(date_str, canc)
                summary, description = self._lesson_texts(canc)
                out.append(
                    CalendarEvent(start=start_dt, end=end_dt, summary=summary, description=description)
                )

        return out

    @staticmethod
    def _replacement_index(cancelled: dict, active: list[dict]) -> int | None:
        """Return the index of the active lesson that replaces a cancelled one.

        Match by student group so a cancelled course is not attached to a parallel
        course of other students; without group data a single active lesson is
        assumed to be the replacement.
        """
        groups = set().union(
            *(student_group_ids(o) for o in cancelled.get("originalLessons") or [])
        )
        if groups:
            matches = [
                i
                for i, lesson in enumerate(active)
                if groups & student_group_ids(lesson.get("actualLesson"))
            ]
            if len(matches) == 1:
                return matches[0]
            if matches or any(student_group_ids(a.get("actualLesson")) for a in active):
                return None
        return 0 if len(active) == 1 else None

    def _lesson_times(self, date_str: str, lesson: dict) -> tuple[datetime, datetime]:
        """Derive start/end datetimes for a lesson."""
        # Prefer explicit classHour times if available
        ch = lesson.get("classHour", {}) or {}
        start_time = ch.get("from") or ch.get("start") or "08:00:00"
        end_time = ch.get("until") or ch.get("end") or "09:00:00"
        try:
            # If there are no concrete times, try to map by hour number
            number = ch.get("number")
            if (not ch.get("from")) and isinstance(number, (int, str)):
                # Default 45-min blocks with common breaks
                # You can adjust these to your school's timetable if needed
                hour_times = {
                    1: ("08:00:00", "08:45:00"),
                    2: ("08:45:00", "09:30:00"),
                    3: ("09:50:00", "10:35:00"),
                    4: ("10:35:00", "11:20:00"),
                    5: ("11:40:00", "12:25:00"),
                    6: ("12:25:00", "13:10:00"),
                    7: ("13:30:00", "14:15:00"),
                    8: ("14:15:00", "15:00:00"),
                    9: ("15:00:00", "15:45:00"),
                    10: ("15:45:00", "16:30:00"),
                }
                try:
                    num = int(normalize_hour(number))
                    mapped = hour_times.get(num)
                    if mapped:
                        start_time, end_time = mapped
                except (TypeError, ValueError):
                    pass

            start_dt = datetime.fromisoformat(f"{date_str} {start_time}")
            end_dt = datetime.fromisoformat(f"{date_str} {end_time}")
            start_dt = dt_util.as_local(start_dt)
            end_dt = dt_util.as_local(end_dt)
        except (TypeError, ValueError):
            # Fallback: 1 Stunde ab Tagesbeginn
            start_dt = dt_util.start_of_local_day(datetime.fromisoformat(date_str))
            end_dt = start_dt + timedelta(hours=1)
        return start_dt, end_dt

    def _lesson_texts(self, lesson: dict) -> tuple[str, str]:
        """Generate summary and description with emoji highlighting (optional)."""
        lesson_type = lesson.get("type", "regularLesson")
        actual = lesson.get("actualLesson", {}) or {}
        # A cancelled lesson has no actualLesson; show what was scheduled instead.
        if not actual and lesson_type == "cancelledLesson":
            originals = [lesson.get("originalLesson"), *(lesson.get("originalLessons") or [])]
            actual = next((o for o in originals if isinstance(o, dict) and o), {})

        # Subjects
        new_sub = (actual.get("subject", {}) or {}).get("abbreviation") or (actual.get("subject", {}) or {}).get("name") or ""
        if not new_sub and lesson.get("subject"):
            s = lesson.get("subject") or {}
            new_sub = s.get("abbreviation") or s.get("name") or ""
        # Determine room name once for title/description
        room = (actual.get("room", {}) or lesson.get("room", {}) or {}).get("name", "")

        # Emoji highlighting only (no ASCII markers, no color hints)
        emoji = ""
        if self.highlight:
            if lesson_type == "cancelledLesson":
                emoji = "❌ "
            elif lesson_type in {
                "substitution",
                "specialLesson",
                "teacherChange",
                "irregularLesson",
                "changedLesson",
            }:
                emoji = "🔁 "
            elif lesson_type == "roomChange":
                emoji = "🚪 "
            elif lesson_type == "exam":
                emoji = "📝 "

        # Build base title from subject + room
        base_title = new_sub or "Unterricht"
        if room:
            base_title = f"{base_title} – {room}"

        # Summary
        if (not self.highlight) and lesson_type == "cancelledLesson":
            # Simple cancellation marker without emojis
            summary = f"X {base_title}"
        else:
            # With highlight (or non-cancelled without highlight): optional emoji prefix
            summary = f"{emoji}{base_title}"

        # Description with teacher and room
        teachers = (actual.get("teachers") or lesson.get("teachers") or [])
        teacher_abbr = ", ".join(
            t.get("abbreviation") or (t.get("firstname", "") + " " + t.get("lastname", "")).strip()
            for t in teachers if isinstance(t, dict)
        )
        change_reason = lesson.get("substitutionText") or lesson.get("comment") or ""
        desc_parts = []
        if teacher_abbr:
            desc_parts.append(f"Lehrer: {teacher_abbr}")
        if room:
            desc_parts.append(f"Raum: {room}")
        if lesson_type != "regularLesson":
            desc_parts.append(f"Typ: {lesson_type}")
        if change_reason:
            desc_parts.append(f"Hinweis: {change_reason}")
        description = "\n".join(desc_parts)
        return summary, description
