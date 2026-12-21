"""Constants used by Mbrella."""

from datetime import timedelta
import json
from pathlib import Path
from typing import Final

from homeassistant.const import Platform

PLATFORMS: Final = [Platform.SENSOR]

ATTRIBUTION: Final = "Data provided by Mbrella"

AUTH0_DOMAIN: Final = "login.mbrella.io"
AUTH0_CLIENT_ID: Final = "DDx8VggL0bAGOaIgvzuka2p17lnSu3Ai"
AUTH0_AUDIENCE: Final = "https://api.mbrella.io"
AUTH0_ORG: Final = "org_PsOtxZUWxdppNypC"
AUTH0_REDIRECT_URI: Final = "https://app.mbrella.io/login"
TOKEN_URL: Final = f"https://{AUTH0_DOMAIN}/oauth/token"

API_URL: Final = "https://api.mbrella.io"

CONF_REFRESH_TOKEN: Final = "refresh_token"

COORDINATOR_UPDATE_INTERVAL = timedelta(minutes=20)
REQUEST_TIMEOUT = 20

manifestfile = Path(__file__).parent / "manifest.json"
with open(manifestfile) as json_file:
    manifest_data = json.load(json_file)

DOMAIN = manifest_data.get("domain")
NAME = manifest_data.get("name")
VERSION = manifest_data.get("version")
ISSUEURL = manifest_data.get("issue_tracker")
