"""Config flow for the Zeptrion integration."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_CHANNELS,
    CONF_CHN_DEV_ID,
    CONF_CHN_DEV_TYPE,
    CONF_CHN_GROUP,
    CONF_CHN_NAME,
    CONF_NUM_CHANNELS,
    DEV_TYPE_NAN,
    DOMAIN,
)

if TYPE_CHECKING:
    from homeassistant.components.zeroconf import ZeroconfServiceInfo

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


class ZeptrionConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Zeptrion."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._num_channels: int = 0

    # ------------------------------------------------------------------
    # Manual setup
    # ------------------------------------------------------------------
    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle manual IP entry."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            self._host = host
            try:
                channels = await self._probe_channels()
            except Exception:
                _LOGGER.exception("Error probing Zeptrion at %s", host)
                errors["base"] = "cannot_connect"
            else:
                if not channels:
                    errors["base"] = "no_devices_found"
                else:
                    return self.async_create_entry(
                        title=f"Zeptrion {host}",
                        data={
                            CONF_HOST: host,
                            CONF_NUM_CHANNELS: self._num_channels,
                            CONF_CHANNELS: channels,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=USER_SCHEMA,
            errors=errors,
        )

    # ------------------------------------------------------------------
    # Zeroconf auto-discovery
    # ------------------------------------------------------------------
    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo):
        """Handle zeroconf discovery."""
        host = discovery_info.host

        # Channel count from the 'type' property e.g. "zapp-4" → 4
        zapp_type: str = discovery_info.properties.get("type", "zapp-1")
        try:
            self._num_channels = int(zapp_type.split("-")[1])
        except (IndexError, ValueError):
            self._num_channels = 1

        self._host = host

        await self.async_set_unique_id(host)
        self._abort_if_unique_id_configured()

        self.context["title_placeholders"] = {"host": host}
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(
        self, user_input: dict[str, Any] | None = None
    ):
        """Confirm adding a zeroconf-discovered device."""
        if user_input is not None:
            try:
                channels = await self._probe_channels()
            except Exception:
                _LOGGER.exception("Failed to probe Zeptrion at %s", self._host)
                return self.async_abort(reason="cannot_connect")

            if not channels:
                return self.async_abort(reason="cannot_connect")

            return self.async_create_entry(
                title=f"Zeptrion {self._host}",
                data={
                    CONF_HOST: self._host,
                    CONF_NUM_CHANNELS: self._num_channels,
                    CONF_CHANNELS: channels,
                },
            )

        return self.async_show_form(
            step_id="zeroconf_confirm",
            description_placeholders={"host": self._host},
        )

    # ------------------------------------------------------------------
    # Channel probing helper
    # ------------------------------------------------------------------
    async def _probe_channels(self) -> dict[str, dict]:
        """Probe all channels and return their descriptions.

        Uses ZeptrionBulb for all channel types (dev_type from XML
        distinguishes bulbs from blinds). Stops early on error after
        channel 1 unless a specific num_channels was given via zeroconf.
        """
        from pyzeptrion.bulb import ZeptrionBulb
        from pyzeptrion.exceptions import ZeptrionConnectionError

        session = async_get_clientsession(self.hass)
        channels: dict[str, dict] = {}
        max_chn = self._num_channels if self._num_channels > 0 else 8

        for chn_int in range(1, max_chn + 1):
            chn_str = str(chn_int)
            device = ZeptrionBulb(self._host, chn_str, session)
            try:
                await device._set_description()
            except ZeptrionConnectionError as exc:
                if chn_int == 1:
                    raise
                _LOGGER.debug(
                    "Channel %s on %s not reachable, stopping probe: %s",
                    chn_str, self._host, exc,
                )
                break

            channels[chn_str] = {
                CONF_CHN_NAME: device.name or "",
                CONF_CHN_GROUP: device.group or "",
                CONF_CHN_DEV_TYPE: device.dev_type or DEV_TYPE_NAN,
                CONF_CHN_DEV_ID: device.dev_id or "",
            }

        if self._num_channels == 0:
            self._num_channels = len(channels)

        return channels
