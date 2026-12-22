"""Diagnostics support for the Schulmanager integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_PASSWORD, CONF_USERNAME, OPT_SOURCE_CALENDARS
from .privacy import redact_data

# unique_id is derived from the login name
REDACT_KEYS = {
    CONF_USERNAME,
    CONF_PASSWORD,
    "jwt",
    "token",
    "authorization",
    "hash",
    "unique_id",
    # Calendar entity ids usually contain the child's name
    OPT_SOURCE_CALENDARS,
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics with secrets redacted and personal data pseudonymized.

    Free text (letters, homework, messages) is dropped: it can name people
    the integration does not know about.
    """
    runtime = entry.runtime_data or {}
    coordinator = runtime.get("coordinator")
    client = runtime.get("client")

    coordinator_data: dict[str, Any] | None = None
    if coordinator is not None:
        coordinator_data = coordinator.data

    raw = {
        "entry": {
            "data": dict(entry.data),
            "options": dict(entry.options),
            "entry_id": entry.entry_id,
            "title": entry.title,
            "unique_id": entry.unique_id,
        },
        "coordinator": {
            "last_update_success": getattr(coordinator, "last_update_success", None),
            "data": coordinator_data,
        },
        "service": {
            "has_token": client.has_token() if client else False,
            "has_bundle_version": client.has_bundle_version() if client else False,
            "student_count": len(client.get_all_students()) if client else 0,
            "teacher_count": len(client.get_all_teachers()) if client else 0,
        },
    }

    redacted: dict[str, Any] = redact_data(
        async_redact_data(raw, REDACT_KEYS), drop_free_text=True
    )
    return redacted
