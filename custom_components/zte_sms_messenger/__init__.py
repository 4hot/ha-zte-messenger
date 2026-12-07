"""ZTE SMS Messenger — Home Assistant-native SMS conversation panel.

Reads existing ZTE NG Router coordinator snapshots, never independently logs in to
or polls the router. Sending intentionally goes through selected HA text/button
entities. SMS contents are kept out of this integration's entity states/events.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .archive import SmsArchive
from .config_flow import valid_selection
from .const import (
    CONF_BUTTON_ENTITY,
    CONF_SENSOR_ENTITY,
    CONF_TEXT_ENTITY,
    CONF_ZTE_ENTRY_ID,
    DOMAIN,
    NEW_SMS_EVENT,
    PANEL_ASSET,
    PANEL_URL,
    PANEL_WEB_COMPONENT,
    UPDATED_EVENT,
    ZTE_DOMAIN,
)
from .model import new_incoming_records, validate_compose


class MessengerManager:
    """One router's SMS archive and serialized send actions."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.zte_entry_id = entry.data[CONF_ZTE_ENTRY_ID]
        self.archive = SmsArchive(hass, entry.entry_id)
        self._send_lock = asyncio.Lock()
        self._sync_lock = asyncio.Lock()
        self._unsub = None
        self._closed = False
        self._initial_inbox_snapshot_loaded = False
        self._active_tasks: set[asyncio.Task] = set()

    @property
    def zte(self) -> dict[str, Any]:
        data = self.hass.data.get(ZTE_DOMAIN, {}).get(self.zte_entry_id)
        return data if isinstance(data, dict) else {}

    @property
    def entity_map(self) -> dict[str, str]:
        return {
            key: self.entry.options.get(key, self.entry.data.get(key, ""))
            for key in (CONF_SENSOR_ENTITY, CONF_TEXT_ENTITY, CONF_BUTTON_ENTITY)
        }

    @property
    def coordinator(self):
        return self.zte.get("coordinator")

    async def async_start(self) -> None:
        await self.archive.async_load()
        coordinator = self.coordinator
        if coordinator is None:
            raise ConfigEntryNotReady("ZTE NG Router SMS coordinator is not ready")
        self._unsub = coordinator.async_add_listener(self._schedule_sync)
        await self.async_sync()

    @callback
    def _schedule_sync(self) -> None:
        if self._closed:
            return
        task = self.hass.async_create_task(self.async_sync())
        self._active_tasks.add(task)
        task.add_done_callback(self._active_tasks.discard)

    async def async_sync(self) -> None:
        async with self._sync_lock:
            coordinator = self.coordinator
            if coordinator is None or not isinstance(coordinator.data, dict):
                return
            sms = coordinator.data.get("sms")
            if not isinstance(sms, dict) or not sms.get("inbox_available"):
                # Failed inbox read never destroys locally saved history.
                return
            messages = sms.get("messages")
            if not isinstance(messages, list):
                return
            known_ids = set(self.archive.records)
            # Never count the initial cached ZTE snapshot as a failed
            # confirmation poll or alert on historic inbound messages.
            was_initialized = self._initial_inbox_snapshot_loaded
            changed = await self.archive.async_import(messages, observe_missing=was_initialized)
            new_incoming = new_incoming_records(known_ids, self.archive.records)
            self._initial_inbox_snapshot_loaded = True
            if changed:
                self._notify()
            if was_initialized and new_incoming:
                await self._notify_new_sms(len(new_incoming))

    def _unread_count(self) -> int:
        return sum(
            1
            for record in self.archive.records.values()
            if record.get("direction") == "in" and not record.get("read")
        )

    @property
    def _ha_notification_id(self) -> str:
        return f"zte_sms_messenger_{self.entry.entry_id}"

    async def _notify_new_sms(self, count: int) -> None:
        # Distinct event for automations/push. No SMS text or phone numbers on the bus.
        self.hass.bus.async_fire(
            NEW_SMS_EVENT,
            {
                "entry_id": self.entry.entry_id,
                "new_count": count,
                "unread_count": self._unread_count(),
            },
        )
        if self.hass.services.has_service("persistent_notification", "create"):
            try:
                await self.hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "notification_id": self._ha_notification_id,
                        "title": "SMS Messenger — новое SMS",
                        "message": "Поступило новое SMS на ZTE NG Router. "
                        "[Открыть SMS Messenger](/zte-sms-messenger).",
                    },
                    blocking=True,
                )
            except HomeAssistantError:
                # Missing UI notification must never break archive sync.
                pass

    async def _dismiss_notification_when_read(self) -> None:
        if self._unread_count() or not self.hass.services.has_service(
            "persistent_notification", "dismiss"
        ):
            return
        try:
            await self.hass.services.async_call(
                "persistent_notification",
                "dismiss",
                {"notification_id": self._ha_notification_id},
                blocking=True,
            )
        except HomeAssistantError:
            pass

    def _notify(self) -> None:
        # The bus event deliberately carries NO phone numbers or message texts.
        self.hass.bus.async_fire(UPDATED_EVENT, {"entry_id": self.entry.entry_id})

    def snapshot(self) -> dict[str, Any]:
        coord = self.coordinator
        sms = (coord.data or {}).get("sms", {}) if coord and isinstance(coord.data, dict) else {}
        zte = self.zte
        pause_until = zte.get("pause_until")
        paused = isinstance(pause_until, datetime) and dt_util.utcnow() < pause_until
        inbox_available = bool(isinstance(sms, dict) and sms.get("inbox_available"))
        capabilities = {
            "online": bool(coord and coord.last_update_success),
            "inbox_available": inbox_available,
            "paused": paused,
            "reauth_required": bool(zte.get("reauth_required")),
            "send_available": all(
                self.hass.states.get(entity) is not None
                and self.hass.states.get(entity).state != "unavailable"
                for entity in (
                    self.entity_map[CONF_TEXT_ENTITY],
                    self.entity_map[CONF_BUTTON_ENTITY],
                )
            ),
        }
        return {
            "entry_id": self.entry.entry_id,
            "router": zte.get("name") or self.entry.title,
            "entities": self.entity_map,
            "capabilities": capabilities,
            **self.archive.snapshot(),
        }

    def _assert_ready(self) -> None:
        if not valid_selection(self.hass, self.zte_entry_id, self.entity_map):
            raise HomeAssistantError(
                "Привязанные сущности ZTE изменились; обновите настройки интеграции"
            )
        coordinator = self.coordinator
        if not coordinator or not coordinator.last_update_success:
            raise HomeAssistantError("ZTE NG Router недоступен или ещё не обновлял данные")
        data = self.zte
        if data.get("reauth_required"):
            raise HomeAssistantError("ZTE NG Router требует повторного входа")
        pause_until = data.get("pause_until")
        if isinstance(pause_until, datetime) and dt_util.utcnow() < pause_until:
            raise HomeAssistantError("ZTE NG Router находится на паузе")
        for key in (CONF_TEXT_ENTITY, CONF_BUTTON_ENTITY):
            state = self.hass.states.get(self.entity_map[key])
            if state is None or state.state == "unavailable":
                raise HomeAssistantError("Сущность отправки ZTE недоступна")

    async def async_send(self, number: str, message: str, user_id: str | None) -> str:
        number, message = validate_compose(number, message)
        async with self._send_lock:
            self._assert_ready()
            record_id = await self.archive.async_create_outgoing(number, message)
            self._notify()
            context = Context(user_id=user_id)
            try:
                await self.hass.services.async_call(
                    "text",
                    "set_value",
                    {
                        "entity_id": self.entity_map[CONF_TEXT_ENTITY],
                        "value": f"{number},{message}",
                    },
                    blocking=True,
                    context=context,
                )
                # This waits for ZTE's send response and command status.
                await self.hass.services.async_call(
                    "button",
                    "press",
                    {"entity_id": self.entity_map[CONF_BUTTON_ENTITY]},
                    blocking=True,
                    context=context,
                )
            except Exception as exc:
                # Could be a rejected send OR a transport failure after sending.
                # Never resend automatically; the user must inspect the modem.
                await self.archive.async_set_status(record_id, "unknown")
                self._notify()
                raise HomeAssistantError(
                    "Отправка не подтверждена. Проверьте SMS на роутере перед повтором."
                ) from exc
            await self.archive.async_set_status(record_id, "sent_to_modem")
            self._notify()
            return record_id

    async def async_mark_read(self, number: str) -> None:
        if await self.archive.async_mark_read(number):
            self._notify()
            await self._dismiss_notification_when_read()

    async def async_delete_message(self, record_id: str) -> bool:
        deleted = await self.archive.async_delete_message(record_id)
        if deleted:
            self._notify()
            await self._dismiss_notification_when_read()
        return deleted

    async def async_set_contact(self, number: str, name: str) -> None:
        await self.archive.async_set_contact(number, name)
        self._notify()

    async def async_stop(self) -> None:
        self._closed = True
        if self._unsub:
            self._unsub()
            self._unsub = None
        for task in tuple(self._active_tasks):
            task.cancel()
        if self._active_tasks:
            await asyncio.gather(*self._active_tasks, return_exceptions=True)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register a static JS module and admin-only WebSocket API once."""
    hass.data.setdefault(DOMAIN, {})
    from .websocket_api import register_commands

    register_commands(hass)
    panel_js = Path(__file__).parent / "frontend" / "zte-sms-messenger.js"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(PANEL_ASSET, str(panel_js), cache_headers=False),
        ]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    zte_entry_id = entry.data[CONF_ZTE_ENTRY_ID]
    if not hass.config_entries.async_get_entry(zte_entry_id):
        raise ConfigEntryNotReady("ZTE NG Router entry does not exist")
    if not valid_selection(
        hass,
        zte_entry_id,
        {
            k: entry.options.get(k, entry.data.get(k, ""))
            for k in (CONF_SENSOR_ENTITY, CONF_TEXT_ENTITY, CONF_BUTTON_ENTITY)
        },
    ):
        raise ConfigEntryNotReady("Selected ZTE SMS entities are unavailable or disabled")

    manager = MessengerManager(hass, entry)
    await manager.async_start()
    root = hass.data[DOMAIN]
    root[entry.entry_id] = manager

    if not root.get("_panel_registered"):
        await panel_custom.async_register_panel(
            hass,
            webcomponent_name=PANEL_WEB_COMPONENT,
            frontend_url_path=PANEL_URL,
            sidebar_title="SMS Messenger",
            sidebar_icon="mdi:message-text-outline",
            module_url=f"{PANEL_ASSET}?v=0.1.10",
            embed_iframe=False,
            require_admin=True,
        )
        root["_panel_registered"] = True

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    root = hass.data.get(DOMAIN, {})
    manager = root.pop(entry.entry_id, None)
    if manager:
        await manager.async_stop()
    if root.get("_panel_registered") and not any(
        isinstance(v, MessengerManager) for v in root.values()
    ):
        frontend.async_remove_panel(hass, PANEL_URL)
        root["_panel_registered"] = False
    return True
