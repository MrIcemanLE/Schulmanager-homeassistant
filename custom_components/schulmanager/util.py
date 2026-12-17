"""Utility helpers for Schulmanager integration."""
from __future__ import annotations

import re
import unicodedata

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.event import async_track_time_change

from .const import DOMAIN

# Teacher ids come from another table than student ids and may collide with them
TEACHER_KEY_PREFIX = "teacher_"

GERMAN_MAP = {
    "ä": "ae",
    "ö": "oe",
    "ü": "ue",
    "Ä": "Ae",
    "Ö": "Oe",
    "Ü": "Ue",
    "ß": "ss",
}

def normalize_student_slug(name: str) -> str:
    """Normalize a student name to a slug identifier."""
    for k, v in GERMAN_MAP.items():
        name = name.replace(k, v)
    name = unicodedata.normalize("NFKD", name)
    name = "".join(ch for ch in name if not unicodedata.combining(ch))
    name = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()
    if not name:
        name = "schueler"
    return name[:60]


def track_midnight(entity: Entity) -> CALLBACK_TYPE:
    """Rewrite the entity state when the date changes, not only on the next fetch."""
    return async_track_time_change(
        entity.hass,
        callback(lambda _: entity.async_write_ha_state()),
        hour=0,
        minute=0,
        second=0,
    )


def is_teacher_key(person_id: str) -> bool:
    """Return True if the id belongs to a teacher of the account."""
    return str(person_id).startswith(TEACHER_KEY_PREFIX)


def person_device_identifier(person_id: str) -> str:
    """Return the device registry identifier of a student or teacher."""
    if is_teacher_key(person_id):
        return str(person_id)
    return f"student_{person_id}"


def person_device_info(person_id: str, name: str) -> DeviceInfo:
    """Return the device of a student or teacher."""
    return DeviceInfo(
        identifiers={(DOMAIN, person_device_identifier(person_id))},
        name=name,
        manufacturer="Schulmanager Online",
        model="Lehrkraft" if is_teacher_key(person_id) else "Schüler",
        suggested_area="Schule",
        configuration_url="https://login.schulmanager-online.de/",
    )
