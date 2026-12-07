"""Private persisted SMS archive for one configured ZTE router."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, MAX_ARCHIVE_MESSAGES
from .model import (
    mark_unconfirmed_outgoing,
    merge_messages,
    new_outgoing,
    normalize_phone,
    timestamp_key,
)


class SmsArchive:
    """Serializes updates and persists only in HA's .storage, not recorder."""

    def __init__(self, hass: HomeAssistant, config_entry_id: str) -> None:
        self._store = Store(hass, 1, f"{DOMAIN}.{config_entry_id}", private=True)
        self._lock = asyncio.Lock()
        self.records: dict[str, dict[str, Any]] = {}
        self.contacts: dict[str, str] = {}
        self.deleted_ids: set[str] = set()

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        records = data.get("records", {})
        contacts = data.get("contacts", {})
        deleted = data.get("deleted_ids", [])
        if isinstance(deleted, list):
            self.deleted_ids = {v for v in deleted if isinstance(v, str) and len(v) <= 256}
        if isinstance(records, dict):
            self.records = {
                k: v for k, v in records.items() if isinstance(k, str) and isinstance(v, dict)
            }
        if isinstance(contacts, dict):
            self.contacts = {str(k): str(v) for k, v in contacts.items() if isinstance(v, str)}
        # Sending during a crash must not be automatically retried.
        recovered = False
        for item in self.records.values():
            if item.get("status") == "sending":
                item["status"] = "unknown"
                recovered = True
        if recovered:
            self._schedule_save()

    def _schedule_save(self) -> None:
        self._store.async_delay_save(self._dump, 1.0)

    def _dump(self) -> dict[str, Any]:
        return {
            "records": self.records,
            "contacts": self.contacts,
            "deleted_ids": sorted(self.deleted_ids),
        }

    async def async_import(
        self, messages: list[dict[str, Any]], *, observe_missing: bool = False
    ) -> bool:
        async with self._lock:
            changed = merge_messages(self.records, messages, MAX_ARCHIVE_MESSAGES, self.deleted_ids)
            # Count only successful subsequent coordinator polls, never a cached
            # startup snapshot or a failed/empty modem read.
            if observe_missing and mark_unconfirmed_outgoing(self.records):
                changed = True
            if changed:
                self._schedule_save()
            return changed

    async def async_create_outgoing(self, number: str, body: str) -> str:
        async with self._lock:
            record = new_outgoing(number, body)
            self.records[record["id"]] = record
            # Durable pending record before any SMS network action.
            await self._store.async_save(self._dump())
            return record["id"]

    async def async_set_status(self, record_id: str, status: str) -> None:
        async with self._lock:
            record = self.records.get(record_id)
            if record and not record.get("router_key"):
                record["status"] = status
                await self._store.async_save(self._dump())

    async def async_delete_message(self, record_id: str) -> bool:
        """Hide a record persistently without deleting anything on the ZTE modem."""
        async with self._lock:
            record = self.records.get(record_id)
            if record is None:
                return False
            # Remember the router identity: future coordinator imports must not restore it.
            self.deleted_ids.add(record_id)
            if record.get("router_key"):
                self.deleted_ids.add(record["router_key"])
            del self.records[record_id]
            # Commit the delete before confirming it to the UI.
            await self._store.async_save(self._dump())
            return True

    async def async_mark_read(self, number: str) -> bool:
        number = normalize_phone(number)
        async with self._lock:
            changed = False
            for record in self.records.values():
                if (
                    record.get("number") == number
                    and record.get("direction") == "in"
                    and not record.get("read")
                ):
                    record["read"] = True
                    changed = True
            if changed:
                self._schedule_save()
            return changed

    async def async_set_contact(self, number: str, name: str) -> None:
        phone = normalize_phone(number)
        async with self._lock:
            if name.strip():
                self.contacts[phone] = name.strip()[:80]
            else:
                self.contacts.pop(phone, None)
            self._schedule_save()

    def snapshot(self) -> dict[str, Any]:
        # No sensitive data goes into entity states, events, or logs.
        records = sorted(
            self.records.values(), key=lambda r: (timestamp_key(r.get("date")), r.get("id", ""))
        )
        return {"messages": records, "contacts": self.contacts}
