"""The Zeptrion integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_CHANNELS,
    CONF_CHN_DEV_ID,
    CONF_CHN_DEV_TYPE,
    CONF_CHN_GROUP,
    CONF_CHN_NAME,
    CONF_HOST,
    DEV_TYPE_BLIND,
    DEV_TYPE_NAN,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import ZeptrionCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a Zeptrion config entry."""
    # pyzeptrion imports are inside the function so the module can be loaded
    # even before HA has installed the requirements.
    from pyzeptrion.bulb import ZeptrionBulb
    from pyzeptrion.blind import ZeptrionBlind

    host: str = entry.data[CONF_HOST]
    channels_data: dict = entry.data[CONF_CHANNELS]
    session = async_get_clientsession(hass)

    devices: dict = {}

    for chn_str, chn_info in channels_data.items():
        dev_type: str = chn_info[CONF_CHN_DEV_TYPE]

        if dev_type == DEV_TYPE_NAN:
            continue

        if dev_type == DEV_TYPE_BLIND:
            device = ZeptrionBlind(host, int(chn_str), session)
            _LOGGER.debug("ch%s: created ZeptrionBlind (%s)", chn_str, chn_info[CONF_CHN_NAME])
        else:
            device = ZeptrionBulb(host, chn_str, session)
            _LOGGER.debug("ch%s: created ZeptrionBulb (%s)", chn_str, chn_info[CONF_CHN_NAME])

        device._name = chn_info[CONF_CHN_NAME]
        device._group = chn_info[CONF_CHN_GROUP]
        device._dev_type = chn_info[CONF_CHN_DEV_TYPE]
        device._dev_id = chn_info[CONF_CHN_DEV_ID]

        devices[chn_str] = device

    _LOGGER.debug("Devices registered: %s", {k: type(v).__name__ for k, v in devices.items()})

    coordinator = ZeptrionCoordinator(hass, host, devices)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
