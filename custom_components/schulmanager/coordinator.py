"""Coordinator for Schulmanager client updates and cooldown management."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from typing import Any, cast

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api_client import SchulmanagerAuthError, SchulmanagerHubClient
from .classbook import EVENT_CLASSBOOK_NEW, classbook_store, entry_keys, flatten_entries
from .const import (
    DEFAULT_SCHEDULE_WEEKS,
    DOMAIN,
    OPT_RANGE_FUTURE_DAYS,
    OPT_RANGE_PAST_DAYS,
    OPT_SCHEDULE_WEEKS,
)
from .privacy import get_logger
from .repairs import async_create_two_factor_issue
from .schedule_export import (
    STATUS_OK,
    STATUS_STALE,
    export_student_schedule,
    without_fetch_time,
)
from .types import IntegrationData
from .utils import (
    CooldownManager,
    get_feature_config,
    get_validated_auto_update_interval,
)

_LOGGER = get_logger(__name__)

EVENT_SCHEDULE_UPDATED = "schulmanager_schedule_updated"


class SchulmanagerCoordinator(DataUpdateCoordinator[IntegrationData]):
    """Coordinator for Schulmanager integration with cooldown support."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: SchulmanagerHubClient,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize the coordinator with cooldown tracking."""
        # Get the update interval from config, with validation
        interval_hours = get_validated_auto_update_interval(config_entry)
        interval_seconds = interval_hours * 3600  # Convert hours to seconds

        super().__init__(
            hass,
            _LOGGER,
            name="SchulmanagerCoordinator",
            update_interval=timedelta(seconds=interval_seconds),
            config_entry=config_entry,
        )
        self.client = client
        self.cooldown_manager = CooldownManager(config_entry)
        self._initial_refresh_done = False
        self._seen_homework: set[str] = set()
        self._seen_grades: set[str] = set()
        # student_id -> keys of announced entries; persisted, unlike the sets above,
        # so entries made while Home Assistant was stopped are still announced
        self._classbook_store = classbook_store(hass, config_entry.entry_id)
        self._seen_classbook: dict[str, set[str]] | None = None
        # student_id -> structured schedule for schulmanager.get_schedule
        self.schedule_exports: dict[str, dict[str, Any]] = {}

        _LOGGER.info(
            "Schulmanager coordinator initialized with %d hour automatic update interval",
            interval_hours
        )

    async def _async_update_data(self) -> IntegrationData:
        """Update data from API with only enabled features to minimize server load."""
        # Get enabled features from config entry options
        if self.config_entry is None:
            raise HomeAssistantError("Config entry is not available")

        enabled_features = get_feature_config(self.config_entry)

        # Get date range configuration for exams
        options = dict(self.config_entry.options or {})
        date_range_config = {
            "past_days": int(options.get(OPT_RANGE_PAST_DAYS, 30)),
            "future_days": int(options.get(OPT_RANGE_FUTURE_DAYS, 180)),
        }

        # Determine schedule weeks (1-3)
        weeks_raw = int(options.get(OPT_SCHEDULE_WEEKS, DEFAULT_SCHEDULE_WEEKS))
        schedule_weeks = max(1, min(3, weeks_raw))

        date_range_config["schedule_weeks"] = schedule_weeks

        _LOGGER.debug(
            "Fetching data with features: %s, schedule_weeks=%s and date range: %s",
            enabled_features,
            schedule_weeks,
            date_range_config,
        )
        try:
            data = await self.client.async_update(enabled_features, date_range_config)
        except SchulmanagerAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except UpdateFailed:
            raise
        except Exception as err:
            raise UpdateFailed(str(err)) from err
        finally:
            # Also when no school could be updated, which then fails the update
            if self.client.two_factor_schools:
                async_create_two_factor_issue(
                    self.hass, self.config_entry, self.client.two_factor_schools
                )

        # Detect new homework/grades after the first successful refresh only
        try:
            if self._initial_refresh_done:
                self._detect_and_fire_events(data)
            else:
                # Seed seen sets but do not fire on initial load
                self._seed_seen_sets(data)
                self._initial_refresh_done = True
        except Exception as err:  # noqa: BLE001 - defensive guard, do not break updates
            _LOGGER.debug("Event detection error: %s", err)

        try:
            await self._async_announce_classbook_entries(
                self.config_entry.entry_id, data, enabled_features["classbook"]
            )
        except Exception:  # Announcing must never break sensor updates
            _LOGGER.exception("Announcing class book entries failed")

        try:
            self._update_schedule_exports(self.config_entry.entry_id, data)
        except Exception:  # noqa: BLE001 - the export must never break sensor updates
            _LOGGER.exception("Building the structured schedule failed")

        return cast(IntegrationData, data)

    async def _async_announce_classbook_entries(
        self, entry_id: str, data: dict[str, Any], enabled: bool
    ) -> None:
        """Fire an event for each new class book entry.

        The first entries of a student only seed the store. An empty answer is
        skipped there, because a failed request looks the same.
        """
        if self._seen_classbook is None:
            stored = await self._classbook_store.async_load() or {}
            self._seen_classbook = {sid: set(keys) for sid, keys in stored.items()}

        if not enabled:
            # Entries made while switched off must not be announced after switching on
            if self._seen_classbook:
                self._seen_classbook = {}
                await self._classbook_store.async_remove()
            return

        names = {str(s.get("id")): s.get("name") for s in data.get("students", [])}
        ent_reg = er.async_get(self.hass)
        payloads: list[dict[str, Any]] = []
        changed = False
        for sid, entry_types in (data.get("classbook") or {}).items():
            if not entry_types and sid not in self._seen_classbook:
                continue
            announce = sid in self._seen_classbook
            seen = self._seen_classbook.setdefault(sid, set())
            changed = changed or not announce
            entries = flatten_entries(entry_types)
            # Oldest first, so several new entries arrive in order
            for key, entry in reversed(list(zip(entry_keys(entries), entries, strict=True))):
                if key in seen:
                    continue
                seen.add(key)
                changed = True
                if announce:
                    payloads.append(
                        {
                            "config_entry_id": entry_id,
                            "student_id": sid,
                            "student_name": names.get(str(sid), ""),
                            # The calendar, as logbook filters drop sensors with a unit
                            "entity_id": ent_reg.async_get_entity_id(
                                "calendar",
                                DOMAIN,
                                f"schulmanager_{entry_id}_{sid}_classbook",
                            ),
                            **entry,
                        }
                    )

        if changed:
            await self._classbook_store.async_save(
                {sid: sorted(keys) for sid, keys in self._seen_classbook.items()}
            )

        if payloads:

            @callback
            def _fire(_hass: HomeAssistant) -> None:
                for payload in payloads:
                    self.hass.bus.async_fire(EVENT_CLASSBOOK_NEW, payload)

            # Automations do not listen yet during startup
            async_at_started(self.hass, _fire)

    def _update_schedule_exports(self, entry_id: str, data: dict[str, Any]) -> None:
        """Rebuild the structured schedules and announce the students whose data changed.

        A failed fetch keeps the last good schedule, marked as stale.
        """
        exports: dict[str, dict[str, Any]] = {}
        for student in [*data.get("students", []), *data.get("teachers", [])]:
            sid = str(student.get("id"))
            export = export_student_schedule(
                entry_id,
                student,
                (data.get("schedule") or {}).get(sid),
            )
            previous = self.schedule_exports.get(sid)
            if export["status"] != STATUS_OK and previous and previous["days"]:
                export = {**previous, "status": STATUS_STALE}
            exports[sid] = export

        changed = [
            sid
            for sid, export in exports.items()
            if sid not in self.schedule_exports
            or without_fetch_time(export)
            != without_fetch_time(self.schedule_exports[sid])
        ]
        self.schedule_exports = exports
        if changed:
            self.hass.bus.async_fire(
                EVENT_SCHEDULE_UPDATED,
                {
                    "config_entry_id": entry_id,
                    "student_ids": changed,
                },
            )

    def _seed_seen_sets(self, data: dict[str, Any]) -> None:
        for st in data.get("students", []):
            sid = st.get("id")
            if not sid:
                continue
            for item in data.get("homework", {}).get(sid, []) or []:
                key = self._homework_key(sid, item)
                if key:
                    self._seen_homework.add(key)
            grades = data.get("grades", {}).get(sid, {}) or {}
            for gkey in self._iter_grade_keys_only(sid, grades):
                self._seen_grades.add(gkey)

    def _detect_and_fire_events(self, data: dict[str, Any]) -> None:
        by_id = {str(s.get("id")): s.get("name") for s in data.get("students", [])}

        # Homework
        for sid, items in (data.get("homework", {}) or {}).items():
            for item in items or []:
                key = self._homework_key(sid, item)
                if not key or key in self._seen_homework:
                    continue
                self._seen_homework.add(key)
                self.hass.bus.async_fire(
                    "schulmanager_homework_new",
                    {
                        "student_id": sid,
                        "student_name": by_id.get(str(sid), ""),
                        "item": item,
                    },
                )

        # Grades
        for sid, grades in (data.get("grades", {}) or {}).items():
            for gkey, payload in self._iter_grade_keys_with_payload(sid, grades):
                if gkey in self._seen_grades:
                    continue
                self._seen_grades.add(gkey)
                self.hass.bus.async_fire(
                    "schulmanager_grade_new",
                    {
                        "student_id": sid,
                        "student_name": by_id.get(str(sid), ""),
                        "subject_id": payload.get("subject_id"),
                        "subject_name": payload.get("subject_name"),
                        "grade": payload.get("grade"),
                    },
                )

    def _homework_key(self, sid: str, item: dict[str, Any]) -> str | None:
        date = str(item.get("date") or "").strip()
        subject = str(item.get("subject") or "").strip()
        hw = str(item.get("homework") or "").strip()
        if not (date and (subject or hw)):
            return None
        return f"{sid}:{date}:{subject}:{hw}"

    def _iter_grade_keys_only(self, sid: str, grades: dict[str, Any]) -> Iterator[str]:
        """Iterate only grade keys for change detection sets."""
        subjects = grades.get("subjects", {}) or {}
        for subject_id, subject in subjects.items():
            for category, grades_list in (subject.get("grades") or {}).items():
                for g in grades_list or []:
                    if not g.get("fires_event", True):
                        continue
                    orig = str(g.get("original_value", g.get("value", "")))
                    date = str(g.get("date", ""))
                    topic = str(g.get("topic", ""))
                    gkey = f"{sid}:{subject_id}:{category}:{date}:{orig}:{topic}"
                    yield gkey

    def _iter_grade_keys_with_payload(
        self, sid: str, grades: dict[str, Any]
    ) -> Iterator[tuple[str, dict[str, Any]]]:
        """Iterate grade keys along with payload details for events."""
        subjects = grades.get("subjects", {}) or {}
        for subject_id, subject in subjects.items():
            subject_name = subject.get("name", f"Fach {subject_id}")
            for category, grades_list in (subject.get("grades") or {}).items():
                for g in grades_list or []:
                    if not g.get("fires_event", True):
                        continue
                    orig = str(g.get("original_value", g.get("value", "")))
                    date = str(g.get("date", ""))
                    topic = str(g.get("topic", ""))
                    gkey = f"{sid}:{subject_id}:{category}:{date}:{orig}:{topic}"
                    yield gkey, {
                        "subject_id": subject_id,
                        "subject_name": subject_name,
                        "grade": g,
                    }

    def has_student_data(self, key: str, student_id: str) -> bool:
        """Return True if the last update fetched this kind of data for the student.

        A failed fetch leaves the student out, so its entities become unavailable.
        """
        data = cast(dict[str, Any] | None, self.data) or {}
        return student_id in (data.get(key) or {})

    def is_manual_refresh_allowed(self) -> bool:
        """Check if a manual refresh is allowed (not in cooldown)."""
        return self.cooldown_manager.can_refresh()

    def get_cooldown_remaining_seconds(self) -> int:
        """Get remaining cooldown time in seconds. Returns 0 if no cooldown active."""
        return self.cooldown_manager.get_remaining_cooldown()

    async def async_request_manual_refresh(self) -> None:
        """Request a manual refresh with cooldown enforcement."""
        if not self.is_manual_refresh_allowed():
            remaining = self.get_cooldown_remaining_seconds()
            raise ServiceValidationError(
                translation_domain="schulmanager",
                translation_key="manual_refresh_cooldown",
                translation_placeholders={"seconds": str(remaining)},
            )

        # Record the manual refresh time
        self.cooldown_manager.record_refresh()
        _LOGGER.info(
            "Manual refresh requested. Next manual refresh allowed in %d seconds.",
            self.cooldown_manager.get_remaining_cooldown()
        )

        # Perform the refresh
        await self.async_request_refresh()
