"""Todo platform for Schulmanager homework lists."""

from __future__ import annotations

import hashlib
from typing import Any, TypedDict, cast

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity
from homeassistant.components.todo.const import TodoListEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import SchulmanagerCoordinator
from .privacy import get_logger
from .util import normalize_student_slug

_LOGGER = get_logger(__name__)

# Coordinator-based, no requests per entity
PARALLEL_UPDATES = 0

# 2: one record per homework instead of a bare status string
STORAGE_VERSION = 2
# Before 0.14.1 statuses were stored per student, shared by all config entries
LEGACY_STORAGE_KEY_PREFIX = f"{DOMAIN}_todo"


class HomeworkRecord(TypedDict, total=False):
    """What Home Assistant remembers about one homework item."""

    status: str
    # ISO timestamp of checking it off; Schulmanager has no done state
    completed: str
    # Deleted in Home Assistant; hidden until Schulmanager no longer lists it
    removed: bool


type StoreData = dict[str, dict[str, HomeworkRecord]]


def _records_from_statuses(statuses: dict[str, str]) -> dict[str, HomeworkRecord]:
    """Convert stored statuses of older versions, dating completion to now."""
    now = dt_util.now().isoformat()
    records: dict[str, HomeworkRecord] = {}
    for uid, status in statuses.items():
        records[uid] = {"status": status}
        if status == TodoItemStatus.COMPLETED:
            records[uid]["completed"] = now
    return records


class _HomeworkStore(Store[StoreData]):
    """Store that converts the status-only format of version 1."""

    async def _async_migrate_func(
        self,
        old_major_version: int,
        old_minor_version: int,
        old_data: dict[str, dict[str, str]],
    ) -> StoreData:
        """Turn the statuses of each student into records."""
        return {sid: _records_from_statuses(s) for sid, s in old_data.items()}


def todo_status_store(hass: HomeAssistant, entry_id: str) -> Store[StoreData]:
    """Return the store of the checked-off homework of a config entry."""
    return _HomeworkStore(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.todo_statuses")


class TodoStatusStore:
    """Homework records per student: student_id -> uid -> record."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the store of a config entry."""
        self._hass = hass
        self._store = todo_status_store(hass, entry_id)
        self.records: StoreData = {}

    async def async_load(self, student_ids: list[str]) -> None:
        """Load the records, taking over the per-student stores of older versions."""
        if (stored := await self._store.async_load()) is not None:
            self.records = stored
            return
        for sid in student_ids:
            legacy = Store[dict[str, Any]](
                self._hass, 1, f"{LEGACY_STORAGE_KEY_PREFIX}_{sid}"
            )
            if (data := await legacy.async_load()) and data.get("statuses"):
                self.records[sid] = _records_from_statuses(data["statuses"])
            await legacy.async_remove()
        if self.records:
            await self._store.async_save(self.records)

    def student(self, student_id: str) -> dict[str, HomeworkRecord]:
        """Return the records of a student, to read and change."""
        return self.records.setdefault(student_id, {})

    async def async_save(self) -> None:
        """Persist the records."""
        await self._store.async_save(self.records)


def _make_uid(student_id: str, item: dict, occurrence: int = 0) -> str:
    """Generate a stable ID for homework items, including duplicates.

    For identical homework payloads we keep the first item's legacy UID and
    disambiguate additional occurrences with an occurrence suffix.
    """
    date = str(item.get("date", "")).strip()
    subject = str(item.get("subject", "")).strip()
    homework = str(item.get("homework", "")).strip()
    key = f"{student_id}_{date}{subject}{homework}"
    if occurrence > 0:
        key = f"{key}#{occurrence}"
    return hashlib.md5(key.encode("utf-8")).hexdigest()


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Schulmanager todo list entities."""
    _LOGGER.debug("Setting up Schulmanager todo entities")

    runtime = entry.runtime_data or {}
    coord = runtime.get("coordinator")
    client = runtime.get("client")
    if coord is None or client is None:
        missing = [
            n for n, v in {"coordinator": coord, "client": client}.items() if v is None
        ]
        _LOGGER.warning(
            "Runtime data incomplete for entry %s: missing %s; skipping todo setup",
            entry.entry_id,
            ", ".join(missing),
        )
        return
    try:
        students = client.get_all_students()
    except Exception as err:
        _LOGGER.exception("Failed to load students for todo: %s", err)
        return

    valid: list[tuple[str, str]] = []
    for st in students:
        if not isinstance(st, dict):
            _LOGGER.debug("Skip non-dict student entry: %r", st)
            continue
        sid = st.get("id")
        name = st.get("name")
        if not sid or not name:
            _LOGGER.debug("Skip student with missing id/name: %r", st)
            continue
        valid.append((sid, name))

    status_store = TodoStatusStore(hass, entry.entry_id)
    await status_store.async_load([sid for sid, _ in valid])

    entities: list[TodoListEntity] = []
    for sid, name in valid:
        _LOGGER.debug("Creating todo entity for student %s (ID: %s)", name, sid)
        entities.append(
            HomeworkTodoList(
                client, coord, sid, name, normalize_student_slug(name), status_store
            )
        )

    _LOGGER.debug("Adding %d todo entities", len(entities))
    # No update_before_add: it would make the coordinator fetch everything again
    async_add_entities(entities)


class HomeworkTodoList(CoordinatorEntity[SchulmanagerCoordinator], TodoListEntity):
    """Todo list entity for student homework."""

    _attr_has_entity_name = True
    _attr_supported_features = (
        TodoListEntityFeature.UPDATE_TODO_ITEM | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(
        self,
        client: Any,
        coordinator: SchulmanagerCoordinator,
        student_id: str,
        student_name: str,
        slug: str,
        status_store: TodoStatusStore,
    ) -> None:
        """Initialize a homework todo list entity for a student."""
        super().__init__(coordinator)
        self.client = client
        self.student_id = student_id
        self.student_name = student_name
        # Stable unique ID, scoped to this config entry so the same student
        # appearing in another entry does not collide with it.
        entry_id = self.coordinator.config_entry.entry_id
        self._attr_unique_id = f"schulmanager_{entry_id}_{self.student_id}_homework"
        # Entity name via translations
        self._attr_translation_key = "homework"
        self._attr_icon = "mdi:clipboard-check-multiple-outline"
        self._attr_todo_items: list[TodoItem] | None = None
        self._status_store = status_store
        self._records = status_store.student(student_id)

        _LOGGER.info(
            "Created HomeworkTodoList for %s (unique_id: %s)",
            student_name,
            self._attr_unique_id,
        )

    async def async_added_to_hass(self) -> None:
        """Handle entity added to hass, apply the persisted todo statuses."""
        await super().async_added_to_hass()
        self._handle_coordinator_update()

    @property
    def available(self) -> bool:
        """Return if entity is available; a failed fetch leaves the student out."""
        return super().available and self.coordinator.has_student_data(
            "homework", self.student_id
        )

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

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        coord_data = cast(dict[str, Any] | None, self.coordinator.data)
        homework_data: dict[str, list[dict[str, Any]]] = (
            {}
            if coord_data is None
            else cast(dict[str, list[dict[str, Any]]], coord_data.get("homework", {}))
        )
        if self.student_id not in homework_data:
            # Failed fetch: keep the items, the entity is unavailable meanwhile
            super()._handle_coordinator_update()
            return
        student_homework = homework_data[self.student_id]

        _LOGGER.debug(
            "Updating homework items for student %s: found %d items",
            self.student_id,
            len(student_homework),
        )

        # Every uid Schulmanager lists, including the ones deleted in HA
        listed: set[str] = set()

        if not student_homework:
            self._attr_todo_items = []
        else:
            todo_items: list[TodoItem] = []
            duplicate_counters: dict[str, int] = {}

            for item in student_homework:
                base_uid = _make_uid(self.student_id, item)
                occurrence = duplicate_counters.get(base_uid, 0)
                uid = (
                    base_uid
                    if occurrence == 0
                    else _make_uid(self.student_id, item, occurrence)
                )
                duplicate_counters[base_uid] = occurrence + 1

                subject = item.get("subject", "").strip()
                homework = item.get("homework", "").strip()
                date = item.get("date", "").strip()

                if subject and homework:
                    title = (
                        f"[{date}] {subject}: {homework}"
                        if date
                        else f"{subject}: {homework}"
                    )
                elif homework:
                    title = homework
                elif subject:
                    title = f"{subject}: (Hausaufgabe)"
                else:
                    title = "Hausaufgabe"

                title = title[:255]

                listed.add(uid)
                record = self._records.get(uid, {})
                if record.get("removed"):
                    continue
                status = TodoItemStatus(
                    record.get("status", TodoItemStatus.NEEDS_ACTION)
                )
                completed = (
                    dt_util.parse_datetime(record["completed"])
                    if status == TodoItemStatus.COMPLETED and "completed" in record
                    else None
                )
                todo_items.append(
                    TodoItem(summary=title, uid=uid, status=status, completed=completed)
                )

            duplicate_uid_groups = sum(
                1 for count in duplicate_counters.values() if count > 1
            )
            if duplicate_uid_groups:
                _LOGGER.debug(
                    "Disambiguated duplicate homework UIDs for student %s: %d groups",
                    self.student_id,
                    duplicate_uid_groups,
                )

            self._attr_todo_items = todo_items

        # Forget records of homework Schulmanager no longer lists
        if stale := [uid for uid in self._records if uid not in listed]:
            for uid in stale:
                del self._records[uid]
            self.hass.async_create_task(self._async_save_records())

        _LOGGER.debug(
            "Updated %d todo items for student %s",
            len(self._attr_todo_items or []),
            self.student_id,
        )
        super()._handle_coordinator_update()

    async def async_create_todo_item(self, _item: TodoItem) -> None:
        """Create a new todo item."""
        raise NotImplementedError(
            "Cannot create items in a homework list from Schulmanager"
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Check off or reopen a homework item; nothing else can be changed."""
        items = self._attr_todo_items or []
        for i, existing in enumerate(items):
            if existing.uid != item.uid or item.uid is None:
                continue
            status = item.status or existing.status
            if status == TodoItemStatus.COMPLETED:
                # Keep the original time when only something else was edited
                completed = existing.completed or dt_util.now()
                self._records[item.uid] = {
                    "status": TodoItemStatus.COMPLETED,
                    "completed": completed.isoformat(),
                }
            else:
                completed = None
                self._records.pop(item.uid, None)
            items[i] = TodoItem(
                summary=existing.summary,
                uid=existing.uid,
                status=status,
                completed=completed,
            )
            await self._async_save_records()
            self.async_write_ha_state()
            return

        _LOGGER.warning(
            "TodoItem with uid %s not found for update",
            (item.uid or "unknown")[:8],
        )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Hide homework items; Schulmanager itself keeps listing them."""
        for uid in uids:
            self._records[uid] = {"removed": True}
        self._attr_todo_items = [
            item for item in self._attr_todo_items or [] if item.uid not in uids
        ]
        await self._async_save_records()
        self.async_write_ha_state()

    async def _async_save_records(self) -> None:
        """Persist the homework records to HA storage."""
        await self._status_store.async_save()
        _LOGGER.debug(
            "Saved %d homework records for student %s",
            len(self._records),
            self.student_id,
        )

    @property
    def should_poll(self) -> bool:
        """No polling needed, coordinator handles updates."""
        return False
