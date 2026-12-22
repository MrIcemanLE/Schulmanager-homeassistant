"""Read-only source calendars whose events appear in a student's calendars (#29, #30)."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import partial
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.components.calendar.const import DATA_COMPONENT
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .privacy import get_logger

_LOGGER = get_logger(__name__)

KIND_SCHOOL_EVENTS = "school_events"
KIND_EXAMS = "exams"
SOURCE_KINDS = (KIND_SCHOOL_EVENTS, KIND_EXAMS)


@dataclass(frozen=True, slots=True)
class SourceEvent:
    """An event of a source calendar, as its subscription delivered it."""

    start: date | datetime
    end: date | datetime
    summary: str
    description: str | None = None
    location: str | None = None

    @property
    def start_date(self) -> date:
        """Return the local day the event starts on."""
        if isinstance(self.start, datetime):
            return dt_util.as_local(self.start).date()
        return self.start

    def subject_and_topic(self) -> tuple[str, str]:
        """Split a title like "Mathe: Bruchrechnen" into subject and topic."""
        subject, separator, topic = self.summary.partition(":")
        if not separator:
            return self.summary.strip(), ""
        return subject.strip(), topic.strip()

    def as_calendar_event(self) -> CalendarEvent:
        """Return the event for one of our calendars."""
        return CalendarEvent(
            start=self.start,
            end=self.end,
            summary=self.summary,
            description=self.description,
            location=self.location,
        )


def parse_event(raw: Mapping[str, Any]) -> SourceEvent | None:
    """Return an event from the subscription payload (CalendarEvent.as_dict)."""
    try:
        start: date | datetime
        end: date | datetime
        if raw.get("all_day"):
            start = date.fromisoformat(raw["start"])
            end = date.fromisoformat(raw["end"])
        else:
            start = dt_util.as_local(datetime.fromisoformat(raw["start"]))
            end = dt_util.as_local(datetime.fromisoformat(raw["end"]))
    except KeyError, TypeError, ValueError:
        _LOGGER.debug("Skip source calendar event without valid times: %r", raw)
        return None
    return SourceEvent(
        start=start,
        end=end,
        summary=str(raw.get("summary") or ""),
        description=raw.get("description"),
        location=raw.get("location"),
    )


def _sort_key(event: SourceEvent) -> datetime:
    if isinstance(event.start, datetime):
        return event.start
    return dt_util.start_of_local_day(event.start)


class SourceCalendars:
    """Subscribe to the source calendars and keep their events for our entities.

    Events are only read through the calendar subscription: calling
    calendar.get_events from a state listener rewrites the state of polling
    calendars and loops.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: DataUpdateCoordinator[Any],
        sources: Mapping[str, Mapping[str, str]],
        past_days: int,
        future_days: int,
    ) -> None:
        """Initialize from the option {student_id: {kind: entity_id}}."""
        self._hass = hass
        self._coordinator = coordinator
        self._sources = {
            str(student_id): {
                kind: entity_id
                for kind, entity_id in kinds.items()
                if kind in SOURCE_KINDS and entity_id
            }
            for student_id, kinds in sources.items()
        }
        self._past_days = past_days
        self._future_days = future_days
        self._entities: dict[str, CalendarEntity | None] = {}
        self._unsubs: dict[str, CALLBACK_TYPE] = {}
        self._events: dict[str, tuple[SourceEvent, ...]] = {}

    @property
    def entity_ids(self) -> set[str]:
        """Return all configured source calendars."""
        return {
            entity_id
            for kinds in self._sources.values()
            for entity_id in kinds.values()
        }

    def has_source(self, student_id: str, kind: str) -> bool:
        """Return True if the student has a source calendar of this kind."""
        return kind in self._sources.get(str(student_id), {})

    def events(self, student_id: str, kind: str) -> tuple[SourceEvent, ...]:
        """Return the last known events of the student's source calendar."""
        entity_id = self._sources.get(str(student_id), {}).get(kind)
        if entity_id is None:
            return ()
        return self._events.get(entity_id, ())

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Attach to the source calendars; return a callback that detaches."""
        entity_ids = self.entity_ids
        if not entity_ids:
            return lambda: None
        unsubs = [
            # The source may load after us or be replaced on its reload
            async_track_state_change_event(
                self._hass, list(entity_ids), self._async_source_changed
            ),
            # The subscription window is fixed, move it with the date
            async_track_time_change(
                self._hass, self._async_new_day, hour=0, minute=0, second=1
            ),
        ]
        for entity_id in entity_ids:
            self._async_attach(entity_id)

        @callback
        def stop() -> None:
            for unsub in unsubs:
                unsub()
            for unsub in self._unsubs.values():
                unsub()
            self._unsubs.clear()
            self._entities.clear()

        return stop

    @callback
    def _async_source_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        if event.data["new_state"] is None:
            self._async_detach(entity_id)
            self._async_set_events(entity_id, ())
            return
        self._async_attach(entity_id)

    @callback
    def _async_new_day(self, _now: datetime) -> None:
        for entity_id in self.entity_ids:
            self._async_attach(entity_id, resubscribe=True)

    @callback
    def _async_detach(self, entity_id: str) -> None:
        if unsub := self._unsubs.pop(entity_id, None):
            unsub()
        self._entities.pop(entity_id, None)

    @callback
    def _async_attach(self, entity_id: str, resubscribe: bool = False) -> None:
        component = self._hass.data.get(DATA_COMPONENT)
        entity = component.get_entity(entity_id) if component else None
        if entity is None or entity.hass is None:
            return
        if entity is self._entities.get(entity_id) and not resubscribe:
            return
        if entity.platform is not None and entity.platform.platform_name == DOMAIN:
            # Our own calendars contain the source events and would grow endlessly
            _LOGGER.warning(
                "Ignoring %s as source calendar: it belongs to Schulmanager",
                entity_id,
            )
            return

        self._async_detach(entity_id)
        self._entities[entity_id] = entity
        start = dt_util.start_of_local_day() - timedelta(days=self._past_days)
        end = dt_util.start_of_local_day() + timedelta(days=self._future_days + 1)
        listener = partial(self._async_events_received, entity_id)
        self._unsubs[entity_id] = entity.async_subscribe_events(start, end, listener)
        # The subscription only reports later changes
        entity.async_update_single_event_listener(start, end, listener)

    @callback
    def _async_events_received(self, entity_id: str, events: list[Any] | None) -> None:
        if events is None:
            # Fetch failed; keep the last known events
            return
        parsed = [
            event
            for raw in events
            if isinstance(raw, Mapping) and (event := parse_event(raw)) is not None
        ]
        parsed.sort(key=_sort_key)
        self._async_set_events(entity_id, tuple(parsed))

    @callback
    def _async_set_events(
        self, entity_id: str, events: tuple[SourceEvent, ...]
    ) -> None:
        # Unchanged events must not rewrite our states: sources report every minute
        if self._events.get(entity_id, ()) == events:
            return
        self._events[entity_id] = events
        self._coordinator.async_update_listeners()
