"""Cover platform for the Zeptrion integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_HOST, DOMAIN, MANUFACTURER
from .coordinator import ZeptrionCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Zeptrion cover entities from a config entry."""
    from pyzeptrion.blind import ZeptrionBlind

    coordinator: ZeptrionCoordinator = hass.data[DOMAIN][entry.entry_id]
    host: str = entry.data[CONF_HOST]

    _LOGGER.debug("Cover setup: coordinator.devices = %s",
                  {k: type(v).__name__ for k, v in coordinator.devices.items()})

    entities = [
        ZeptrionCoverEntity(coordinator, device, chn_str, host)
        for chn_str, device in coordinator.devices.items()
        if isinstance(device, ZeptrionBlind)
    ]

    _LOGGER.debug("Cover setup: adding %d cover entities", len(entities))
    async_add_entities(entities)


class ZeptrionCoverEntity(CoordinatorEntity[ZeptrionCoordinator], CoverEntity):
    """Representation of a Zeptrion blind/cover channel."""

    _attr_has_entity_name = True
    _attr_device_class = CoverDeviceClass.SHADE
    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )

    def __init__(
        self,
        coordinator: ZeptrionCoordinator,
        device,
        chn_str: str,
        host: str,
    ) -> None:
        super().__init__(coordinator)
        self._device = device
        self._chn_str = chn_str

        self._attr_unique_id = device.dev_id
        self._attr_name = device.name or f"Channel {chn_str}"

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, host)},
            name=f"Zeptrion {host}",
            manufacturer=MANUFACTURER,
            model="Zeptrion Wi-Fi",
        )
        _LOGGER.debug("ZeptrionCoverEntity created: %s (ch%s)", self._attr_name, chn_str)

    @property
    def is_closed(self) -> bool | None:
        """Return None — the Zeptrion API does not expose position, so the
        state is always unknown. This keeps all buttons (open/close/stop)
        enabled in the HA UI regardless of the last known state."""
        return None

    @property
    def is_opening(self) -> bool:
        return False

    @property
    def is_closing(self) -> bool:
        return False

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the cover."""
        _LOGGER.debug("async_open_cover called for %s", self._attr_name)
        try:
            await self._device.move_open()
        except Exception as exc:
            _LOGGER.error("Failed to open %s: %s", self._attr_name, exc, exc_info=True)
            return
        await self.coordinator.async_request_refresh()

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the cover."""
        _LOGGER.debug("async_close_cover called for %s", self._attr_name)
        try:
            await self._device.move_close()
        except Exception as exc:
            _LOGGER.error("Failed to close %s: %s", self._attr_name, exc, exc_info=True)
            return
        await self.coordinator.async_request_refresh()

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the cover."""
        _LOGGER.debug("async_stop_cover called for %s", self._attr_name)
        try:
            await self._device.stop()
        except Exception as exc:
            _LOGGER.error("Failed to stop %s: %s", self._attr_name, exc, exc_info=True)
            return
        await self.coordinator.async_request_refresh()
