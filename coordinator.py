"""DataUpdateCoordinator for the Zeptrion integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)


class ZeptrionCoordinator(DataUpdateCoordinator):
    """Coordinator that polls state for all channels of one Zeptrion host."""

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        devices: dict,
    ) -> None:
        """Initialize the coordinator.

        Args:
            hass:    The HA instance.
            host:    The device IP (used for naming and logging).
            devices: Dict mapping channel string → pyzeptrion device object.
                     Only active channels (non-NaN) are included.
        """
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{host}",
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.host = host
        self.devices = devices  # {chn_str: device_object}

    async def _async_update_data(self) -> dict[str, bool]:
        """Poll get_state() for every active channel.

        Returns a dict {chn_str: bool} — True = on/open, False = off/closed.
        Raises UpdateFailed only when all channels fail (device unreachable).
        Per-channel failures fall back to the last known state.
        """
        states: dict[str, bool] = {}
        all_failed = True

        from pyzeptrion.exceptions import ZeptrionConnectionError

        for chn_str, device in self.devices.items():
            try:
                state = await device.get_state()
                states[chn_str] = state
                all_failed = False
            except Exception as exc:
                _LOGGER.warning(
                    "Failed to get state for Zeptrion channel %s on %s: %s",
                    chn_str,
                    self.host,
                    exc,
                    exc_info=True,
                )
                # Fall back to last known state so other channels stay functional
                if self.data and chn_str in self.data:
                    states[chn_str] = self.data[chn_str]
                else:
                    states[chn_str] = False

        if all_failed:
            raise UpdateFailed(
                f"Could not connect to Zeptrion device at {self.host}"
            )

        return states
