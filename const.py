"""Constants for the Zeptrion integration."""

DOMAIN = "zeptrion"

# Config entry data keys
CONF_HOST = "host"
CONF_NUM_CHANNELS = "num_channels"
CONF_CHANNELS = "channels"

# Channel data sub-keys
CONF_CHN_NAME = "name"
CONF_CHN_GROUP = "group"
CONF_CHN_DEV_TYPE = "dev_type"
CONF_CHN_DEV_ID = "dev_id"

# Device type strings as returned by pyzeptrion
DEV_TYPE_BULB_ONOFF = "Bulb on/off"
DEV_TYPE_BULB_DIMMABLE = "Bulb dimmable"
DEV_TYPE_BLIND = "Blind"
DEV_TYPE_NAN = "NaN"

# Polling interval in seconds
SCAN_INTERVAL_SECONDS = 30

# Platforms
PLATFORMS = ["light", "cover"]

# Manufacturer
MANUFACTURER = "Feller / Schneider Electric"
