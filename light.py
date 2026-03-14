"""Light platform for the Zeptrion integration."""
from __future__ import annotations

import logging
import math
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_HOST,
    DEV_TYPE_BULB_DIMMABLE,
    DEV_TYPE_BULB_ONOFF,
    DOMAIN,
    MANUFACTURER,
)
from .coordinator import ZeptrionCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Zeptrion light entities from a config entry."""
    from pyzeptrion.bulb import ZeptrionBulb

    coordinator: ZeptrionCoordinator = hass.data[DOMAIN][entry.entry_id]
    host: str = entry.data[CONF_HOST]

    entities = [
        ZeptrionLightEntity(coordinator, device, chn_str, host)
        for chn_str, device in coordinator.devices.items()
        if isinstance(device, ZeptrionBulb)
        and device.dev_type in (DEV_TYPE_BULB_ONOFF, DEV_TYPE_BULB_DIMMABLE)
    ]
    async_add_entities(entities)


class ZeptrionLightEntity(CoordinatorEntity[ZeptrionCoordinator], LightEntity):
    """Representation of a Zeptrion light channel."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ZeptrionCoordinator,
        device: ZeptrionBulb,
        chn_str: str,
        host: str,
    ) -> None:
        super().__init__(coordinator)
        self._device = device
        self._chn_str = chn_str

        self._attr_unique_id = device.dev_id
        self._attr_name = device.name or f"Channel {chn_str}"

        if device.dev_type == DEV_TYPE_BULB_DIMMABLE:
            self._attr_color_mode = ColorMode.BRIGHTNESS
            self._attr_supported_color_modes = {ColorMode.BRIGHTNESS}
        else:
            self._attr_color_mode = ColorMode.ONOFF
            self._attr_supported_color_modes = {ColorMode.ONOFF}

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, host)},
            name=f"Zeptrion {host}",
            manufacturer=MANUFACTURER,
            model="Zeptrion Wi-Fi",
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if the light is on."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._chn_str)

    @property
    def brightness(self) -> int | None:
        """Return brightness (0–255).

        The Zeptrion API only exposes on/off, not actual brightness level.
        We report 255 when on so HA shows the slider at full, and None when
        off so no stale value is displayed.
        """
        if self._device.dev_type != DEV_TYPE_BULB_DIMMABLE:
            return None
        state = (
            self.coordinator.data.get(self._chn_str)
            if self.coordinator.data
            else None
        )
        return 255 if state else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the light, optionally to a specific brightness."""
        from pyzeptrion.exceptions import ZeptrionConnectionError

        brightness: int | None = kwargs.get(ATTR_BRIGHTNESS)
        try:
            if (
                brightness is not None
                and self._device.dev_type == DEV_TYPE_BULB_DIMMABLE
            ):
                # HA brightness: 0–255 → pyzeptrion level: 0–100
                level = math.ceil(brightness / 255 * 100)
                await self._device.set_level(level)
            else:
                await self._device.on()
        except ZeptrionConnectionError as exc:
            _LOGGER.error("Failed to turn on %s: %s", self.name, exc)
            return
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the light."""
        from pyzeptrion.exceptions import ZeptrionConnectionError

        try:
            await self._device.off()
        except ZeptrionConnectionError as exc:
            _LOGGER.error("Failed to turn off %s: %s", self.name, exc)
            return
        await self.coordinator.async_request_refresh()
