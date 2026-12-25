"""Constants for the FamilyFi integration."""

from __future__ import annotations

from datetime import timedelta
import json
from pathlib import Path
from typing import Final

DOMAIN: Final = "familyfi"
MANUFACTURER: Final = "FamilyFi"

CONF_DEVICE_ID: Final = "device_id"
CONF_INSTANCE_ID: Final = "instance_id"
CONF_PAIRING_CODE: Final = "pairing_code"
CONF_FROM_APP: Final = "from_app"

# FamilyFi has no push to Home Assistant: the integration reads every 30 seconds, and again right
# after each of its own writes. These reads touch FamilyFi's database only, never the gateway.
SCAN_INTERVAL: Final = timedelta(seconds=30)
# Whether FamilyFi's installer is set up changes rarely, and reading it may make FamilyFi ask
# GitHub again, so it is read at most this often.
INSTALLER_INTERVAL: Final = timedelta(minutes=30)

# FamilyFi pairs Home Assistant as its own kind of device, with one scope: household controls,
# answering asks and installing updates.
CLIENT_TYPE: Final = "home-assistant"
SCOPE: Final = "home-assistant:full"

# The API that draws each group's card (`?include=status`) and pairs Home Assistant as its own kind of device.
MIN_API_VERSION: Final = "2.2.0"
# From here every group takes block, unblock, resume and extend, each rule enable, and each ask one
# answer. The paths used before it (2.x) leave this integration once no household runs 2.x.
SIMPLER_API_VERSION: Final = "3.0.0"
# The newest FamilyFi whose changes this integration knows: a later major may have moved them again.
NEWEST_API_MAJOR: Final = 3

# This integration's own version, which FamilyFi keeps as the paired device's `appVersion`: sent at
# pairing and at every renewal, as every FamilyFi client does from API 2.3.0.
INTEGRATION_VERSION: Final[str] = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))["version"]
