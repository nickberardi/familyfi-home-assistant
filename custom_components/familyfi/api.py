"""A small client for FamilyFi's HTTP API, as Home Assistant paired with Connect Home Assistant.

The integration holds a one-hour bearer and a refresh token that changes on every renewal.
FamilyFi ends the sign-in if a spent refresh token is used again after its replacement has been
used, so the new pair is saved before the new bearer is ever sent, and only one renewal runs at
a time.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import json
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import INTEGRATION_VERSION

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
# Renew a little before the hour is up, so a request never goes out with a bearer about to lapse.
RENEW_MARGIN = timedelta(minutes=5)
TIMEOUT = aiohttp.ClientTimeout(total=20)


class FamilyFiError(Exception):
    """FamilyFi refused a request or could not be reached.

    The message is FamilyFi's own words, or this integration's in English. Then `word` is their key in the
    translations' `common` and `values` what they are filled with, for `FamilyFiCoordinator.error_text`.
    """

    def __init__(
        self, message: str, *, status: int | None = None, code: str | None = None, word: str | None = None, values: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.word = word
        self.values = values or {}


class FamilyFiConnectionError(FamilyFiError):
    """FamilyFi could not be reached."""


class FamilyFiAuthError(FamilyFiError):
    """The sign-in has ended: a new pairing code is needed."""


@dataclass(frozen=True)
class PairingCode:
    """What a Connect Home Assistant code carries."""

    url: str
    invite_id: str
    token: str
    fingerprint: str | None
    client_type: str | None


def decode_pairing_code(code: str) -> PairingCode:
    """Decode a pairing code (base64url JSON with `url` and `code`, `<inviteId>.<token>`)."""
    text = code.strip()
    try:
        payload = json.loads(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))
        url = str(payload["url"]).rstrip("/")
        invite_id, _, token = str(payload["code"]).partition(".")
    except (ValueError, KeyError, TypeError) as err:
        raise ValueError("invalid_code") from err
    if not url.startswith(("http://", "https://")) or not invite_id or not token:
        raise ValueError("invalid_code")
    return PairingCode(url, invite_id, token, payload.get("fingerprint"), payload.get("clientType"))


def request_language(language: str, country: str | None) -> str:
    """The `Accept-Language` FamilyFi writes its text by: a language, and the country its times and dates follow.

    A region already in the language (`de-CH`, `es-419`) wins over the country. A script (`zh-Hans`) isn't one.
    """
    has_region = any(len(part) == 2 or part.isdigit() for part in language.split("-")[1:])
    return f"{language}-{country}" if country and not has_region else language


def home_language(hass: HomeAssistant) -> str:
    """What Home Assistant is set to now. Read for each request, as it can change while Home Assistant runs."""
    return request_language(hass.config.language, hass.config.country)


async def _json(response: aiohttp.ClientResponse) -> Any:
    try:
        return await response.json(content_type=None)
    except (aiohttp.ContentTypeError, ValueError):
        return None


def _error(status: int, body: Any) -> FamilyFiError:
    error = body.get("error") if isinstance(body, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    kind = FamilyFiAuthError if status == 401 or code in {"invalid_refresh", "refresh_reused", "unauthenticated"} else FamilyFiError
    if message:
        return kind(message, status=status, code=code)
    return kind(f"FamilyFi answered HTTP {status}", status=status, code=code, word="http_error", values={"status": str(status)})


async def _request(session: aiohttp.ClientSession, method: str, url: str, *, language: str, body: Any = None) -> Any:
    _status, data, _etag = await _exchange(session, method, url, language=language, body=body)
    return data


async def _exchange(
    session: aiohttp.ClientSession,
    method: str,
    url: str,
    *,
    language: str,
    token: str | None = None,
    body: Any = None,
    if_none_match: str | None = None,
) -> tuple[int, Any, str | None]:
    """One call: its status, its body and its `ETag`. A 304 to `if_none_match` has no body."""
    headers = {"accept": "application/json", "accept-language": language}
    if token:
        headers["authorization"] = f"Bearer {token}"
    if if_none_match:
        headers["if-none-match"] = if_none_match
    try:
        async with session.request(method, url, json=body, headers=headers, timeout=TIMEOUT) as response:
            if response.status == 304 and if_none_match:
                return 304, None, if_none_match
            data = await _json(response)
            if response.status >= 400:
                raise _error(response.status, data)
            return response.status, data, response.headers.get("etag")
    except (aiohttp.ClientError, TimeoutError) as err:
        raise FamilyFiConnectionError(f"FamilyFi could not be reached: {err}", word="unreachable", values={"error": str(err)}) from err


async def fetch_identity(session: aiohttp.ClientSession, url: str, language: str) -> dict[str, Any]:
    """The household's public identity (no session): its `instanceId` and `keyFingerprint`."""
    return await _request(session, "GET", f"{url}/api/v1/connection/identity", language=language)


async def claim(session: aiohttp.ClientSession, url: str, code: PairingCode, device_name: str, language: str) -> dict[str, Any]:
    """Spend a pairing code: the answer holds the bearer, the refresh token and the device."""
    return await _request(
        session,
        "POST",
        f"{url}/api/v1/paired/invites/{code.invite_id}/claim",
        language=language,
        body={"token": code.token, "deviceName": device_name, "appVersion": INTEGRATION_VERSION},
    )


def _expires(session_info: dict[str, Any] | None) -> str:
    at = (session_info or {}).get("expiresAt")
    return at or (datetime.now(UTC) + timedelta(hours=1)).isoformat()


def wire_time(at: datetime) -> str:
    """A time as FamilyFi writes one: UTC, milliseconds, ending in Z."""
    return at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.") + f"{at.microsecond // 1000:03d}Z"


class FamilyFiClient:
    """Signed-in calls to one household, its tokens kept in a Store of their own (by the household's
    `instanceId`, so a claim made while setting up is saved before the config entry exists)."""

    def __init__(self, hass: HomeAssistant, session: aiohttp.ClientSession, instance_id: str, url: str, language: Callable[[], str]) -> None:
        self.url = url.rstrip("/")
        self._session = session
        self._language = language
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"familyfi.{instance_id}", private=True, atomic_writes=True)
        self._tokens: dict[str, Any] | None = None
        self._lock = asyncio.Lock()
        # Each read's last tagged answer, by path, with the language it was asked for in: sent back as
        # If-None-Match while that language is still the one asked for, and returned again on a 304,
        # the same object. Never change an answer in place: a later 304 would hand back the change.
        self._kept: dict[str, tuple[str, str, Any]] = {}

    async def async_save_claim(self, answer: dict[str, Any]) -> None:
        """Keep a claim's or a renewal's token pair."""
        self._tokens = {
            "token": answer["token"],
            "refresh_token": answer["refreshToken"],
            "expires_at": _expires(answer.get("session")),
        }
        await self._store.async_save(self._tokens)

    async def async_remove(self) -> None:
        """Forget the tokens, when the entry is removed."""
        await self._store.async_remove()

    async def _tokens_now(self) -> dict[str, Any]:
        if self._tokens is None:
            self._tokens = await self._store.async_load()
        if not self._tokens:
            raise FamilyFiAuthError("No FamilyFi sign-in is saved.", word="no_sign_in")
        return self._tokens

    async def _bearer(self, *, refused: str | None = None) -> str:
        """The bearer to send; `refused` is one FamilyFi just answered 401 to, renewed unless another call already did."""
        async with self._lock:
            tokens = await self._tokens_now()
            expires = datetime.fromisoformat(tokens["expires_at"].replace("Z", "+00:00"))
            if tokens["token"] != refused and expires - RENEW_MARGIN > datetime.now(UTC):
                return tokens["token"]
            answer = await _request(
                self._session,
                "POST",
                f"{self.url}/api/v1/auth/refresh",
                language=self._language(),
                body={"refreshToken": tokens["refresh_token"], "appVersion": INTEGRATION_VERSION},
            )
            # Saved before the new bearer is used: the refresh token just spent stays good only
            # until then, so a restart in between still renews.
            await self.async_save_claim(answer)
            return answer["token"]

    async def request(self, method: str, path: str, body: Any = None) -> Any:
        """A signed-in call, renewing once if FamilyFi says the bearer has lapsed. A read FamilyFi
        says is unchanged since its last answer (304) returns that answer, the same object."""
        language = self._language()
        kept = self._kept.get(path) if method == "GET" else None
        if kept and kept[0] != language:
            kept = None
        if_none_match = kept[1] if kept else None
        token = await self._bearer()
        try:
            answer = await _exchange(self._session, method, f"{self.url}{path}", language=language, token=token, body=body, if_none_match=if_none_match)
        except FamilyFiAuthError as err:
            if err.status != 401:
                raise
            answer = await _exchange(
                self._session,
                method,
                f"{self.url}{path}",
                language=language,
                token=await self._bearer(refused=token),
                body=body,
                if_none_match=if_none_match,
            )
        status, data, etag = answer
        if status == 304 and kept:
            return kept[2]
        if method == "GET":
            if etag:
                self._kept[path] = (language, etag, data)
            else:
                self._kept.pop(path, None)
        return data

    async def health(self) -> dict[str, Any]:
        """Health with the update check; needs no session."""
        return await _request(self._session, "GET", f"{self.url}/api/v1/health", language=self._language())
