"""Models used by Mbrella."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict


class MbrellaConfigEntryData(TypedDict):
    """Config entry for the Mbrella integration."""

    refresh_token: str | None
    token: dict | None
    auth0_cookie: str | None
    did_cookie: str | None


@dataclass
class MbrellaItem:
    """Mbrella item model."""

    name: str = ""
    key: str = ""
    type: str = ""
    translation_key: str = ""
    state: str | int | float | bool | None = None
    device_key: str = ""
    device_name: str = ""
    device_model: str = ""
    extra_attributes: dict = field(default_factory=dict)
