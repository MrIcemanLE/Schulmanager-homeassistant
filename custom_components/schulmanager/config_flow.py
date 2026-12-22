"""Config flow for the Schulmanager integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigEntryBaseFlow,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .api_client import (
    SchulmanagerAuthError,
    SchulmanagerHubClient,
    SchulmanagerTwoFactorRequiredError,
)
from .const import (
    CONF_PASSWORD,
    CONF_USER_DEVICES,
    CONF_USERNAME,
    DEFAULT_OPTIONS,
    DOMAIN,
    MAX_REFRESH_COOLDOWN,
    MIN_REFRESH_COOLDOWN,
    OPT_ENABLE_CLASSBOOK,
    OPT_ENABLE_EXAMS,
    OPT_ENABLE_GRADES,
    OPT_ENABLE_HOMEWORK,
    OPT_ENABLE_LETTERS,
    OPT_ENABLE_MESSAGES,
    OPT_ENABLE_SCHEDULE,
    OPT_ENABLE_SICK_NOTES,
    OPT_RANGE_FUTURE_DAYS,
    OPT_RANGE_PAST_DAYS,
    OPT_REFRESH_COOLDOWN,
    OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT,
    OPT_SCHEDULE_HIGHLIGHT,
    OPT_SCHEDULE_WEEKS,
    OPT_SOURCE_CALENDARS,
)
from .privacy import get_logger
from .repairs import CODE_SCHEMA, CONF_CODE, school_label
from .source_calendars import KIND_EXAMS, KIND_SCHOOL_EVENTS

_LOGGER = get_logger(__name__)

# Form field per source calendar kind; the field names stay fixed for translations
SOURCE_CALENDAR_FIELDS = {
    KIND_SCHOOL_EVENTS: "school_events_calendar",
    KIND_EXAMS: "exams_calendar",
}

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): cv.string,
        vol.Required(CONF_PASSWORD): cv.string,
    }
)


class SourceCalendarSteps(ConfigEntryBaseFlow):
    """Step asking for the source calendars of one student after the other."""

    # Students still to ask about, and the answers so far
    _pending_students: list[dict[str, Any]] | None = None
    _source_calendars: dict[str, dict[str, str]]
    _stored_calendars: Mapping[str, Mapping[str, str]]

    def _async_start_calendars(
        self,
        students: list[dict[str, Any]],
        stored: Mapping[str, Mapping[str, str]],
    ) -> None:
        self._pending_students = [s for s in students if s.get("id") and s.get("name")]
        self._source_calendars = {}
        self._stored_calendars = stored

    async def _async_finish_calendars(
        self, source_calendars: dict[str, dict[str, str]]
    ) -> ConfigFlowResult:
        raise NotImplementedError

    async def async_step_calendars(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the source calendars of the next student."""
        assert self._pending_students is not None
        if user_input is not None:
            student_id = str(self._pending_students.pop(0)["id"])
            selected = {
                kind: user_input[field]
                for kind, field in SOURCE_CALENDAR_FIELDS.items()
                if user_input.get(field)
            }
            # Students without a selection are left out, as are removed students
            if selected:
                self._source_calendars[student_id] = selected
        if not self._pending_students:
            return await self._async_finish_calendars(self._source_calendars)

        student = self._pending_students[0]
        stored = self._stored_calendars.get(str(student["id"]), {})
        selector = EntitySelector(
            EntitySelectorConfig(
                domain="calendar", exclude_entities=self._own_calendars()
            )
        )
        schema = vol.Schema(
            {vol.Optional(field): selector for field in SOURCE_CALENDAR_FIELDS.values()}
        )
        return self.async_show_form(
            step_id="calendars",
            # Suggested, not default: a default would refill a cleared selector
            data_schema=self.add_suggested_values_to_schema(
                schema,
                {
                    field: stored[kind]
                    for kind, field in SOURCE_CALENDAR_FIELDS.items()
                    if kind in stored
                },
            ),
            description_placeholders={"student": student["name"]},
            last_step=len(self._pending_students) == 1,
        )

    def _own_calendars(self) -> list[str]:
        """Return the calendars of this integration; they cannot be a source."""
        return [
            entity.entity_id
            for entity in er.async_get(self.hass).entities.values()
            if entity.platform == DOMAIN and entity.domain == "calendar"
        ]


class SchulmanagerConfigFlow(SourceCalendarSteps, ConfigFlow, domain=DOMAIN):
    """Config flow for the Schulmanager integration."""

    # Must match the highest version handled by async_migrate_entry in
    # __init__.py - Home Assistant only calls async_migrate_entry when
    # entry.version < VERSION, so a stale VERSION here silently skips all
    # pending migrations (this was the case until 2026-09-20: VERSION stayed
    # at 1 while migrations up to v3 existed but never ran).
    VERSION = 8
    MINOR_VERSION = 1

    # Devices remembered after two-factor codes, used for the final login
    _user_devices: list[dict[str, Any]] | None = None
    _entry_data: dict[str, Any]

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial user step by validating credentials."""
        errors = {}

        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=USER_SCHEMA)

        username = user_input[CONF_USERNAME]
        password = user_input[CONF_PASSWORD]

        # Ensure we don't add duplicates: use username as unique ID
        await self.async_set_unique_id(username.lower())
        self._abort_if_unique_id_configured()

        # Test the connection and get student data
        hub = SchulmanagerHubClient(
            self.hass, username, password, user_devices=self._user_devices
        )
        try:
            # Single call handles both single- and multi-school detection automatically
            await hub.async_login()

            if hub.get_two_factor_pending():
                return await self._async_start_two_factor(hub, user_input)

            if not hub.has_token():
                errors["base"] = "invalid_auth"
            else:
                students = hub.get_all_students()
                teachers = hub.get_all_teachers()
                if not students and not teachers:
                    errors["base"] = "no_students"
                else:
                    _LOGGER.info(
                        "Found %d students and %d teachers", len(students), len(teachers)
                    )

                    # Build entry data; store schools (multi-school) or institution_id (single-school)
                    entry_data: dict[str, Any] = {
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                    }
                    if devices := hub.get_user_devices():
                        entry_data[CONF_USER_DEVICES] = devices
                    detected_schools = hub.get_detected_schools()
                    if detected_schools:
                        entry_data["schools"] = detected_schools
                    elif (inst_id := hub.get_institution_id()) is not None:
                        entry_data["institution_id"] = inst_id
                        _LOGGER.debug("Stored institutionId %s", inst_id)

                    self._entry_data = entry_data
                    self._async_start_calendars(students, {})
                    return await self.async_step_calendars()

        except SchulmanagerTwoFactorRequiredError:
            return await self._async_start_two_factor(hub, user_input)
        except SchulmanagerAuthError:
            errors["base"] = "invalid_auth"
        except Exception:
            _LOGGER.exception("Failed to connect to Schulmanager")
            errors["base"] = "cannot_connect"

            # Log path to debug dumps for troubleshooting
            _LOGGER.error(
                "Login failed. Debug dumps are available in: "
                "config/custom_components/schulmanager/debug/"
            )

        if errors:
            return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

        # Should not reach here, but return error form as fallback
        return self.async_show_form(
            step_id="user",
            data_schema=USER_SCHEMA,
            errors={"base": "unknown"},
        )

    async def _async_finish_calendars(
        self, source_calendars: dict[str, dict[str, str]]
    ) -> ConfigFlowResult:
        """Create the entry once every student was asked."""
        options: dict[str, Any] = DEFAULT_OPTIONS.copy()
        if source_calendars:
            options[OPT_SOURCE_CALENDARS] = source_calendars
        return self.async_create_entry(
            title="Schulmanager Online", data=self._entry_data, options=options
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication step for updating credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm reauthentication with new credentials and update entry."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            if reauth_entry.unique_id is not None:
                # Another login would silently turn this entry into another account
                await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
                self._abort_if_unique_id_mismatch(reason="wrong_account")

            hub = SchulmanagerHubClient(
                self.hass,
                user_input[CONF_USERNAME],
                user_input[CONF_PASSWORD],
                user_devices=reauth_entry.data.get(CONF_USER_DEVICES),
            )
            try:
                await hub.async_login(
                    schools=reauth_entry.data.get("schools"),
                    institution_id=reauth_entry.data.get("institution_id"),
                )
            except SchulmanagerTwoFactorRequiredError:
                return await self._async_start_two_factor(hub, user_input)
            except SchulmanagerAuthError:
                errors["base"] = "invalid_auth"
            except Exception:
                _LOGGER.exception("Reauthentication with Schulmanager failed")
                errors["base"] = "cannot_connect"
            else:
                if hub.get_two_factor_pending():
                    return await self._async_start_two_factor(hub, user_input)
                if hub.has_token():
                    return self._async_finish_reauth(user_input, hub)
                # Stored schools are logged into one by one and do not raise
                failed = hub.get_failed_schools()
                errors["base"] = (
                    "invalid_auth"
                    if any(school["reason"] == "password" for school in failed)
                    else "cannot_connect"
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self.add_suggested_values_to_schema(
                USER_SCHEMA,
                {CONF_USERNAME: (user_input or reauth_entry.data)[CONF_USERNAME]},
            ),
            errors=errors,
        )

    @callback
    def _async_finish_reauth(
        self, credentials: dict[str, Any], hub: SchulmanagerHubClient
    ) -> ConfigFlowResult:
        """Store the new credentials and devices and reload the entry."""
        reauth_entry = self._get_reauth_entry()
        update_data: dict[str, Any] = {
            CONF_USERNAME: credentials[CONF_USERNAME],
            CONF_PASSWORD: credentials[CONF_PASSWORD],
        }
        if (existing_schools := reauth_entry.data.get("schools")) is not None:
            update_data["schools"] = existing_schools
        elif (inst_id := reauth_entry.data.get("institution_id")) is not None:
            update_data["institution_id"] = inst_id
        if devices := hub.get_user_devices():
            update_data[CONF_USER_DEVICES] = devices
        return self.async_update_reload_and_abort(reauth_entry, data=update_data)

    async def _async_start_two_factor(
        self, hub: SchulmanagerHubClient, credentials: dict[str, Any]
    ) -> ConfigFlowResult:
        """Ask for a code for each school account that has 2FA enabled."""
        self._hub = hub
        self._credentials = credentials
        return await self.async_step_two_factor()

    async def async_step_two_factor(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Log in with a two-factor code so Schulmanager remembers this device."""
        account = self._hub.get_two_factor_pending()[0]
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await self._hub.async_register_device(
                    account, user_input[CONF_CODE].strip()
                )
            except SchulmanagerTwoFactorRequiredError:
                errors["base"] = "invalid_code"
            except Exception:
                _LOGGER.exception("Login with two-factor code failed")
                errors["base"] = "cannot_connect"
            else:
                if self._hub.get_two_factor_pending():
                    return await self.async_step_two_factor()
                if self.source == SOURCE_REAUTH:
                    return self._async_finish_reauth(self._credentials, self._hub)
                # Log in again, now with the remembered devices
                self._user_devices = self._hub.get_user_devices()
                return await self.async_step_user(self._credentials)

        return self.async_show_form(
            step_id="two_factor",
            data_schema=CODE_SCHEMA,
            errors=errors,
            description_placeholders={"school": school_label(account["label"])},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return SchulmanagerOptionsFlowHandler()


class SchulmanagerOptionsFlowHandler(SourceCalendarSteps, OptionsFlow):
    """Handle Schulmanager options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user choose between the general options and the calendars."""
        return self.async_show_menu(
            step_id="init", menu_options=["general", "source_calendars"]
        )

    @callback
    def _async_save(self, changes: dict[str, Any]) -> ConfigFlowResult:
        """Store the changed options; each step only edits part of them."""
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_source_calendars(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start asking for the source calendars of the loaded students."""
        runtime = getattr(self.config_entry, "runtime_data", None) or {}
        client = runtime.get("client")
        if client is None:
            return self.async_abort(reason="not_loaded")
        students = client.get_all_students()
        if not students:
            return self.async_abort(reason="no_students_loaded")
        self._async_start_calendars(
            students, self.config_entry.options.get(OPT_SOURCE_CALENDARS) or {}
        )
        return await self.async_step_calendars()

    async def _async_finish_calendars(
        self, source_calendars: dict[str, dict[str, str]]
    ) -> ConfigFlowResult:
        """Store the calendars of all students."""
        return self._async_save({OPT_SOURCE_CALENDARS: source_calendars})

    async def async_step_general(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Render and handle the general options."""
        if user_input is not None:
            return self._async_save(user_input)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    OPT_ENABLE_SCHEDULE,
                    default=opts.get(
                        OPT_ENABLE_SCHEDULE, DEFAULT_OPTIONS[OPT_ENABLE_SCHEDULE]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_HOMEWORK,
                    default=opts.get(
                        OPT_ENABLE_HOMEWORK, DEFAULT_OPTIONS[OPT_ENABLE_HOMEWORK]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_EXAMS,
                    default=opts.get(
                        OPT_ENABLE_EXAMS, DEFAULT_OPTIONS[OPT_ENABLE_EXAMS]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_GRADES,
                    default=opts.get(
                        OPT_ENABLE_GRADES, DEFAULT_OPTIONS[OPT_ENABLE_GRADES]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_LETTERS,
                    default=opts.get(
                        OPT_ENABLE_LETTERS, DEFAULT_OPTIONS[OPT_ENABLE_LETTERS]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_MESSAGES,
                    default=opts.get(
                        OPT_ENABLE_MESSAGES, DEFAULT_OPTIONS[OPT_ENABLE_MESSAGES]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_CLASSBOOK,
                    default=opts.get(
                        OPT_ENABLE_CLASSBOOK, DEFAULT_OPTIONS[OPT_ENABLE_CLASSBOOK]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_ENABLE_SICK_NOTES,
                    default=opts.get(
                        OPT_ENABLE_SICK_NOTES, DEFAULT_OPTIONS[OPT_ENABLE_SICK_NOTES]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_RANGE_PAST_DAYS,
                    default=opts.get(
                        OPT_RANGE_PAST_DAYS, DEFAULT_OPTIONS[OPT_RANGE_PAST_DAYS]
                    ),
                ): cv.positive_int,
                vol.Required(
                    OPT_RANGE_FUTURE_DAYS,
                    default=opts.get(
                        OPT_RANGE_FUTURE_DAYS, DEFAULT_OPTIONS[OPT_RANGE_FUTURE_DAYS]
                    ),
                ): cv.positive_int,
                vol.Required(
                    OPT_REFRESH_COOLDOWN,
                    default=opts.get(
                        OPT_REFRESH_COOLDOWN, DEFAULT_OPTIONS[OPT_REFRESH_COOLDOWN]
                    ),
                ): vol.All(cv.positive_int, vol.Range(min=MIN_REFRESH_COOLDOWN, max=MAX_REFRESH_COOLDOWN)),
                vol.Required(
                    OPT_SCHEDULE_WEEKS,
                    default=opts.get(
                        OPT_SCHEDULE_WEEKS, DEFAULT_OPTIONS[OPT_SCHEDULE_WEEKS]
                    ),
                ): vol.All(cv.positive_int, vol.Range(min=1, max=3)),
                vol.Required(
                    OPT_SCHEDULE_HIGHLIGHT,
                    default=opts.get(
                        OPT_SCHEDULE_HIGHLIGHT, DEFAULT_OPTIONS[OPT_SCHEDULE_HIGHLIGHT]
                    ),
                ): cv.boolean,
                vol.Required(
                    OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT,
                    default=opts.get(
                        OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT,
                        DEFAULT_OPTIONS[OPT_SCHEDULE_HIDE_CANCELLED_NO_HIGHLIGHT],
                    ),
                ): cv.boolean,
            }
        )
        return self.async_show_form(step_id="general", data_schema=schema)
