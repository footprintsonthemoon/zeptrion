# Zeptrion — Home Assistant Custom Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
![HA Version](https://img.shields.io/badge/HA-2024.1%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

<p align="center">
  <img src="assets/hero.png" alt="Zeptrion Home Assistant Integration" width="100%">
</p>

A Home Assistant custom integration for **Zeptrion Wi-Fi** devices made by [Feller AG](https://www.feller.ch) (Schneider Electric). Supports lights (on/off and dimmable) and covers (blinds/shutters).

For the implementation, I used the API documentation provided by Feller AG. Unfortunately, this documentation has been discontinued since March 2025.

---

## Features

- **Auto-discovery** — Zeptrion devices are discovered automatically via Zeroconf (mDNS)
- **GUI setup** — configure entirely through the Home Assistant UI, no YAML needed
- **Lights** — on/off switching and brightness control for dimmable channels
- **Covers** — open, close and stop for blind/shutter channels
- **Local polling** — communicates directly with devices on your local network, no cloud

---

## Supported devices

Tested with:
- [2-channel module](https://online-katalog.feller.ch/kat_details.php?fnr=3340-2-B.ZEP)
- [4-channel module](https://online-katalog.feller.ch/kat_details.php?fnr=3340-4-B.FMI.61)

Any Zeptrion Wi-Fi device implementing the `/zrap/` REST API should work.

| API `cat` | Type | HA entity |
|-----------|------|-----------|
| 1 | Bulb on/off | `light` |
| 3 | Bulb dimmable | `light` (with brightness) |
| 5 / 6 | Blind / Shutter | `cover` |
| -1 | Unassigned | — (skipped) |

---

## Requirements

- Home Assistant 2024.1 or newer
- [`pyzeptrion`](https://pypi.org/project/pyzeptrion/) — installed automatically by HA
- One or more Zeptrion Wi-Fi devices on your local network

---

## Installation

### Via HACS (recommended)

1. Open HACS → **Integrations** → ⋮ → **Custom repositories**
2. Add `https://github.com/footprintsonthemoon/zeptrion` as **Integration**
3. Search for **Zeptrion** and install
4. Restart Home Assistant

### Manual

1. Copy the `zeptrion` folder into your HA `custom_components/` directory:
   ```
   config/
   └── custom_components/
       └── zeptrion/
   ```
2. Restart Home Assistant

---

## Setup

After restarting HA, Zeptrion devices on your network are discovered automatically via Zeroconf.

**Option A — Auto-discovery**
1. Go to **Settings → Integrations**
2. A discovered Zeptrion device will appear — click **Configure** and confirm

**Option B — Manual**
1. Go to **Settings → Integrations → + Add Integration**
2. Search for **Zeptrion**
3. Enter the IP address of your device

Each physical Zeptrion host is added as a separate integration entry. All channels on that host appear as entities grouped under one device.

---

## Entities

### Light

| Attribute | Value |
|-----------|-------|
| Domain | `light` |
| On/Off bulb | `ColorMode.ONOFF` |
| Dimmable bulb | `ColorMode.BRIGHTNESS` |

> **Note on dimming:** The Zeptrion API does not expose the current brightness level — only on/off state. `set_level()` uses a calibrated press-and-hold strategy (ramps to 100%, then dims down for a proportional duration). See [`pyzeptrion`](https://pypi.org/project/pyzeptrion/) for details.

### Cover

| Attribute | Value |
|-----------|-------|
| Domain | `cover` |
| Device class | `shade` |
| Supported features | Open, Close, Stop |

> **Note:** The Zeptrion API does not expose blind position, so the cover state is always shown as unknown. All three buttons remain active at all times.

---

## Architecture

```
config_flow.py      — Zeroconf auto-discovery + manual IP setup
__init__.py         — Entry setup: rebuilds device objects from stored config
coordinator.py      — DataUpdateCoordinator, polls state every 30 s
light.py            — LightEntity (on/off + dimmable with brightness slider)
cover.py            — CoverEntity (open / close / stop)
```

The integration stores channel descriptions (name, type, unique ID) in the config entry during setup, so HA restarts never require re-probing the devices.

---

## Underlying library

This integration is built on top of **[pyzeptrion](https://pypi.org/project/pyzeptrion/)**, an async Python library for the Zeptrion REST API.

---

## License

MIT — see [LICENSE](LICENSE).
