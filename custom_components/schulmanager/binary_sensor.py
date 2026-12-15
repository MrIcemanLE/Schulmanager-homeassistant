"""Binary sensor platform for Schulmanager integration."""

from typing import Any, cast

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import SchulmanagerCoordinator
from .privacy import get_logger
from .sick_notes import current_sick_note
from .types import IntegrationData
from .util import track_midnight

_LOGGER = get_logger(__name__)

# Coordinator-based, no requests per entity
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Schulmanager binary sensor entities."""
    runtime = entry.runtime_data or {}
    coord: SchulmanagerCoordinator | None = runtime.get("coordinator")
    if coord is None:
        _LOGGER.warning(
            "Runtime data incomplete for entry %s: missing coordinator; "
            "skipping binary sensor setup",
            entry.entry_id,
        )
        return

    data = cast(IntegrationData | None, coord.data)
    if data is None:
        return

    # Only present if enabled and the school offers the module
    async_add_entities(
        SickNoteBinarySensor(coord, student["id"], student["name"])
        for student in data.get("students", [])
        if student["id"] in data.get("sick_notes", {})
    )


class SickNoteBinarySensor(
    CoordinatorEntity[SchulmanagerCoordinator], BinarySensorEntity
):
    """On while a sick note covers the current day."""

    _attr_has_entity_name = True
    _attr_translation_key = "sick_today"
    _attr_icon = "mdi:emoticon-sick-outline"
    # Health data that the state history does not need
    _unrecorded_attributes = frozenset({"notes"})

    def __init__(
        self, coordinator: SchulmanagerCoordinator, student_id: str, student_name: str
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.student_id = student_id
        self.student_name = student_name
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"schulmanager_{entry_id}_{student_id}_sick_today"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, f"student_{self.student_id}")},
            name=self.student_name,
            manufacturer="Schulmanager Online",
            model="Schüler",
            suggested_area="Schule",
            configuration_url="https://login.schulmanager-online.de/",
        )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return super().available and self.coordinator.has_student_data(
            "sick_notes", self.student_id
        )

    async def async_added_to_hass(self) -> None:
        """Move to the new day at midnight."""
        await super().async_added_to_hass()
        self.async_on_remove(track_midnight(self))

    def _notes(self) -> list[dict[str, Any]]:
        data = cast(IntegrationData | None, self.coordinator.data)
        if data is None:
            return []
        return data.get("sick_notes", {}).get(self.student_id) or []

    def _current(self) -> dict[str, Any] | None:
        return current_sick_note(self._notes(), dt_util.now().date())

    @property
    def is_on(self) -> bool:
        """Return True if a sick note covers today."""
        return self._current() is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the note of today, the number of open excuses and the recent notes."""
        notes = self._notes()
        attributes: dict[str, Any] = {
            "unexcused_count": sum(1 for note in notes if not note["excused"]),
            "notes": notes,
        }
        if current := self._current():
            attributes |= current
        return attributes
