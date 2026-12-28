"""Config flow for the Star Projector Infrared integration."""

import asyncio
from typing import Any, override

import probatio

from homeassistant.components.infrared import (
    DOMAIN as INFRARED_DOMAIN,
    async_get_emitters,
    async_get_receivers,
    async_send_command,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import (
    CONF_AUTO_OFF,
    CONF_EMITTER,
    CONF_LASER_ON,
    CONF_NEBULA_ON,
    CONF_POWER,
    CONF_RECEIVER,
    DEFAULT_AUTO_OFF,
    DOMAIN,
)
from .model import Key
from .projector import key_command

TEST_GAP = 2.5


class StarProjectorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a star projector."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._data: dict[str, Any] = {}

    def _schema(self) -> probatio.Schema:
        def infrared(entity_ids: list[str]) -> EntitySelector:
            return EntitySelector(
                EntitySelectorConfig(
                    domain=INFRARED_DOMAIN, include_entities=entity_ids
                )
            )

        fields: dict[Any, Any] = {
            probatio.Required(CONF_EMITTER): infrared(async_get_emitters(self.hass))
        }
        if receivers := async_get_receivers(self.hass):
            fields[probatio.Optional(CONF_RECEIVER)] = infrared(receivers)
        fields[probatio.Optional(CONF_POWER)] = EntitySelector(
            EntitySelectorConfig(domain="switch")
        )
        fields[probatio.Required(CONF_AUTO_OFF, default=DEFAULT_AUTO_OFF)] = (
            NumberSelector(
                NumberSelectorConfig(
                    min=0,
                    max=24,
                    step=0.5,
                    unit_of_measurement="h",
                    mode=NumberSelectorMode.BOX,
                )
            )
        )
        return probatio.Schema(fields)

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the infrared hardware."""
        if not async_get_emitters(self.hass):
            return self.async_abort(reason="no_emitter")
        if user_input is not None:
            self._async_abort_entries_match({CONF_EMITTER: user_input[CONF_EMITTER]})
            self._data = user_input
            return await self.async_step_test()
        return self.async_show_form(step_id="user", data_schema=self._schema())

    async def async_step_test(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Toggle the nebula twice and ask what happened."""
        try:
            for _ in range(2):
                await async_send_command(
                    self.hass, self._data[CONF_EMITTER], key_command(Key.LED)
                )
                await asyncio.sleep(TEST_GAP)
        except HomeAssistantError:
            return self.async_show_menu(
                step_id="test_failed", menu_options=["test", "user"]
            )
        return self.async_show_menu(
            step_id="test", menu_options=["state", "test", "user"]
        )

    async def async_step_state(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what is lit, because the projector cannot tell."""
        if user_input is not None:
            return self.async_create_entry(
                title="Star projector", data={**self._data, **user_input}
            )
        return self.async_show_form(
            step_id="state",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_NEBULA_ON, default=True): BooleanSelector(),
                    probatio.Required(CONF_LASER_ON, default=True): BooleanSelector(),
                }
            ),
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the hardware without losing the entities."""
        entry = self._get_reconfigure_entry()
        if not async_get_emitters(self.hass):
            return self.async_abort(reason="no_emitter")
        if user_input is not None:
            if user_input[CONF_EMITTER] != entry.data[CONF_EMITTER]:
                self._async_abort_entries_match(
                    {CONF_EMITTER: user_input[CONF_EMITTER]}
                )
            kept = {
                key: entry.data[key]
                for key in (CONF_NEBULA_ON, CONF_LASER_ON)
                if key in entry.data
            }
            return self.async_update_reload_and_abort(
                entry, data={**kept, **user_input}
            )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(self._schema(), entry.data),
        )
