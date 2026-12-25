"""Models used by Mbrella."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict


class MbrellaAuthServiceCredentials(TypedDict):
    """Credentials for the auth-service container, used to log in again automatically."""

    url: str
    api_key: str
    email: str
    password: str


class MbrellaConfigEntryData(TypedDict):
    """Config entry for the Mbrella integration."""

    refresh_token: str | None
    token: dict | None
    auth0_cookie: str | None
    did_cookie: str | None
    auth_service: MbrellaAuthServiceCredentials | None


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
