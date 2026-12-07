"""Admin-only WebSocket API. SMS contents never traverse HA event payloads."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN


def register_commands(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_state)
    websocket_api.async_register_command(hass, ws_send)
    websocket_api.async_register_command(hass, ws_read)
    websocket_api.async_register_command(hass, ws_contact)
    websocket_api.async_register_command(hass, ws_delete)


def manager_for(hass: HomeAssistant, entry_id: str | None):
    from . import MessengerManager

    entries = {
        k: v for k, v in hass.data.get(DOMAIN, {}).items() if isinstance(v, MessengerManager)
    }
    if not entry_id and entries:
        return next(iter(entries.values()))
    return entries.get(entry_id)


def all_entries(hass: HomeAssistant) -> list[dict[str, str]]:
    from . import MessengerManager

    return [
        {"entry_id": k, "title": v.entry.title}
        for k, v in hass.data.get(DOMAIN, {}).items()
        if isinstance(v, MessengerManager)
    ]


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/state",
        vol.Optional("entry_id"): str,
    }
)
@websocket_api.require_admin
@callback
def ws_state(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    manager = manager_for(hass, msg.get("entry_id"))
    connection.send_result(
        msg["id"],
        {
            "routers": all_entries(hass),
            "selected": manager.snapshot() if manager else None,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/send",
        vol.Required("entry_id"): str,
        vol.Required("number"): str,
        vol.Required("message"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_send(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    manager = manager_for(hass, msg["entry_id"])
    if manager is None:
        connection.send_error(msg["id"], "not_found", "SMS router not found")
        return
    try:
        record_id = await manager.async_send(msg["number"], msg["message"], connection.user.id)
    except Exception as exc:
        # Do not log or echo the SMS text.
        connection.send_error(msg["id"], "send_failed", str(exc))
        return
    connection.send_result(msg["id"], {"record_id": record_id})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/read",
        vol.Required("entry_id"): str,
        vol.Required("number"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_read(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    manager = manager_for(hass, msg["entry_id"])
    if not manager:
        connection.send_error(msg["id"], "not_found", "SMS router not found")
        return
    await manager.async_mark_read(msg["number"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/contact",
        vol.Required("entry_id"): str,
        vol.Required("number"): str,
        vol.Required("name"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_contact(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    manager = manager_for(hass, msg["entry_id"])
    if not manager:
        connection.send_error(msg["id"], "not_found", "SMS router not found")
        return
    if len(msg["number"]) > 80:
        connection.send_error(msg["id"], "invalid_format", "Phone number too long")
        return
    await manager.async_set_contact(msg["number"], msg["name"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/delete",
        vol.Required("entry_id"): str,
        vol.Required("record_id"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_delete(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Delete only from the private HA archive; never call the ZTE delete API."""
    manager = manager_for(hass, msg["entry_id"])
    if manager is None:
        connection.send_error(msg["id"], "not_found", "SMS router not found")
        return
    if len(msg["record_id"]) > 256:
        connection.send_error(msg["id"], "invalid_format", "Invalid message id")
        return
    if not await manager.async_delete_message(msg["record_id"]):
        connection.send_error(msg["id"], "not_found", "Message not found")
        return
    connection.send_result(msg["id"], {"deleted": True})
