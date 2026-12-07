"""UI config flow: select existing SMS entities from one ZTE NG Router."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_BUTTON_ENTITY,
    CONF_SENSOR_ENTITY,
    CONF_TEXT_ENTITY,
    CONF_ZTE_ENTRY_ID,
    DOMAIN,
    ENTITY_UNIQUE_SUFFIXES,
    ZTE_DOMAIN,
)


def entity_choices(hass, zte_entry_id: str) -> dict[str, list[str]]:
    """Only expose expected entities that belong to the selected ZTE instance."""
    registry = er.async_get(hass)
    results: dict[str, list[str]] = {}
    for key, (domain, suffix) in ENTITY_UNIQUE_SUFFIXES.items():
        results[key] = sorted(
            entry.entity_id
            for entry in registry.entities.values()
            if entry.config_entry_id == zte_entry_id
            and entry.domain == domain
            and entry.platform == ZTE_DOMAIN
            and entry.unique_id == f"{zte_entry_id}{suffix}"
            and entry.disabled_by is None
        )
    return results


def valid_selection(hass, zte_entry_id: str, values: dict[str, str]) -> bool:
    choices = entity_choices(hass, zte_entry_id)
    return all(values.get(key) in choices[key] for key in ENTITY_UNIQUE_SUFFIXES)


def entities_schema(choices: dict[str, list[str]], defaults: dict[str, str] | None = None):
    defaults = defaults or {}
    fields: dict[Any, Any] = {}
    for key in (CONF_SENSOR_ENTITY, CONF_TEXT_ENTITY, CONF_BUTTON_ENTITY):
        options = choices[key]
        if not options:
            return None
        preferred = defaults.get(key) if defaults.get(key) in options else options[0]
        fields[vol.Required(key, default=preferred)] = vol.In(options)
    return vol.Schema(fields)


class ZteSmsMessengerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a single ZTE instance."""

    VERSION = 1

    def __init__(self) -> None:
        self._zte_entry_id: str | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        zte_entries = self.hass.config_entries.async_entries(ZTE_DOMAIN)
        if not zte_entries:
            return self.async_abort(reason="zte_not_installed")
        if user_input is not None:
            choice = user_input[CONF_ZTE_ENTRY_ID]
            if choice not in {entry.entry_id for entry in zte_entries}:
                return self.async_show_form(
                    step_id="user",
                    data_schema=self._router_schema(zte_entries),
                    errors={"base": "invalid_router"},
                )
            self._zte_entry_id = choice
            return await self.async_step_entities()
        if len(zte_entries) == 1:
            self._zte_entry_id = zte_entries[0].entry_id
            return await self.async_step_entities()
        return self.async_show_form(
            step_id="user",
            data_schema=self._router_schema(zte_entries),
        )

    @staticmethod
    def _router_schema(zte_entries):
        options = {entry.entry_id: entry.title for entry in zte_entries}
        return vol.Schema({vol.Required(CONF_ZTE_ENTRY_ID): vol.In(options)})

    async def async_step_entities(self, user_input: dict[str, Any] | None = None):
        zte_id = self._zte_entry_id
        if not zte_id or not self.hass.config_entries.async_get_entry(zte_id):
            return self.async_abort(reason="zte_not_installed")
        choices = entity_choices(self.hass, zte_id)
        schema = entities_schema(choices)
        if schema is None:
            return self.async_abort(reason="sms_entities_missing")
        if user_input is not None:
            if not valid_selection(self.hass, zte_id, user_input):
                return self.async_show_form(
                    step_id="entities",
                    data_schema=schema,
                    errors={"base": "invalid_entities"},
                )
            await self.async_set_unique_id(zte_id)
            self._abort_if_unique_id_configured()
            zte_entry = self.hass.config_entries.async_get_entry(zte_id)
            return self.async_create_entry(
                title=f"SMS: {zte_entry.title}",
                data={CONF_ZTE_ENTRY_ID: zte_id, **user_input},
            )
        return self.async_show_form(step_id="entities", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ZteSmsMessengerOptionsFlow(config_entry)


class ZteSmsMessengerOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry) -> None:
        self._entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        zte_id = self._entry.data[CONF_ZTE_ENTRY_ID]
        choices = entity_choices(self.hass, zte_id)
        schema = entities_schema(choices, {**self._entry.data, **self._entry.options})
        if schema is None:
            return self.async_abort(reason="sms_entities_missing")
        if user_input is not None:
            if not valid_selection(self.hass, zte_id, user_input):
                return self.async_show_form(
                    step_id="init",
                    data_schema=schema,
                    errors={"base": "invalid_entities"},
                )
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=schema)
