"""Client for the Hearth box's local HTTP API (see the firmware repo's docs and DEVICE_API.md)."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import REFUSAL_MESSAGES
from .faults import tidy_fault_names

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)
CLIENT_HEADERS = {"Hearth-Client": "home_assistant"}


class HearthError(Exception):
    """Base error for the Hearth client."""


class HearthConnectionError(HearthError):
    """The box could not be reached or sent something unusable."""


class HearthAuthError(HearthError):
    """The box wants a password or a signature, which this integration does not support.

    `local_api_off` is set when the owner switched the box's old unsigned API off in the app (`auth_required`, API
    spec §3); otherwise the box has a web password set.
    """

    def __init__(self, message: str, local_api_off: bool = False) -> None:
        super().__init__(message)
        self.local_api_off = local_api_off


class HearthRequestError(HearthError):
    """The box answered with an error and a reason (for example a rejected timer list).

    `care` is set when Heater Care refused a stop or a start (firmware 1.61): "min_run" or "min_off".
    """

    def __init__(self, message: str, care: str | None = None) -> None:
        super().__init__(message)
        self.care = care


class HearthClient:
    """Talks to one Hearth box. JSON over plain HTTP on port 80."""

    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        self._session = session
        self.set_host(host)
        # The box's HTTP server is small; one request at a time keeps it happy.
        self._lock = asyncio.Lock()

    @property
    def host(self) -> str:
        """The address requests go to."""
        return self._host

    def set_host(self, host: str) -> None:
        """Point at a new address (the box moved, for example a new DHCP lease after a restart)."""
        self._host = host
        self._base = f"http://[{host}]" if ":" in host else f"http://{host}"

    @property
    def host_url(self) -> str:
        """Base URL of the box, for the device page's "visit" link."""
        return self._base

    async def _request(self, method: str, path: str, body: Any = None, allow_missing: bool = False) -> Any:
        async with self._lock:
            try:
                async with self._session.request(
                    method,
                    f"{self._base}{path}",
                    json=body,
                    timeout=REQUEST_TIMEOUT,
                    # firmware 1.104: names Home Assistant in the box's timer change log (GET /api/info "timers_log")
                    headers=CLIENT_HEADERS,
                ) as resp:
                    if resp.status == 401:
                        try:
                            data = await resp.json(content_type=None)
                        except (aiohttp.ContentTypeError, ValueError):
                            data = None
                        if isinstance(data, dict) and data.get("error") == "auth_required":
                            raise HearthAuthError(
                                "The box only lets in the people on its list "
                                "(Sharing, 'Only people on this list' in the Tillerwell app)",
                                local_api_off=True,
                            )
                        raise HearthAuthError("The box has a web password set, which is not supported")
                    # 400: the box says why in words; 409: safe mode (firmware 1.103) says so with a reason code
                    if resp.status in (400, 409):
                        try:
                            data = await resp.json(content_type=None)
                        except (aiohttp.ContentTypeError, ValueError):
                            data = None
                        reason = data.get("error") if isinstance(data, dict) else None
                        if not isinstance(reason, str):
                            reason = None
                        care = data.get("care") if isinstance(data, dict) else None
                        raise HearthRequestError(
                            REFUSAL_MESSAGES.get(reason) or reason or "The box rejected the request", care
                        )
                    if resp.status == 404 and allow_missing:
                        return None
                    if resp.status >= 400:
                        raise HearthConnectionError(f"The box answered HTTP {resp.status}")
                    return await resp.json(content_type=None)
            except (TimeoutError, aiohttp.ClientError, ValueError) as err:
                raise HearthConnectionError(f"Cannot reach the box: {err}") from err

    async def get_info(self) -> dict[str, Any]:
        """Identity and network facts: `device_name`, `version`, `rssi`, `web_password_set`, ..."""
        data = await self._request("GET", "/api/info")
        if not isinstance(data, dict) or "device_name" not in data:
            raise HearthConnectionError("That is not a Hearth box")
        return data

    async def get_fuel_day(self, date: str) -> dict[str, Any] | None:
        """One day of the fuel log by power level (Hearth 1.64), None when the box keeps none for it."""
        data = await self._request("GET", f"/api/fuel/day?date={date}", allow_missing=True)
        return data if isinstance(data, dict) else None

    async def get_runs(self, limit: int = 10) -> dict[str, Any] | None:
        """The newest runs (Hearth 1.82), None on older firmware."""
        data = await self._request("GET", f"/api/runs?limit={limit}", allow_missing=True)
        return data if isinstance(data, dict) else None

    async def get_health(self) -> dict[str, Any] | None:
        """Heater health and servicing (Hearth 1.84), None on older firmware."""
        data = await self._request("GET", "/api/health", allow_missing=True)
        return data if isinstance(data, dict) else None

    async def get_service(self) -> dict[str, Any] | None:
        """Servicing (Hearth 1.85), None on older firmware."""
        data = await self._request("GET", "/api/service", allow_missing=True)
        return data if isinstance(data, dict) else None

    async def get_status(self) -> dict[str, Any]:
        """The live status document."""
        data = await self._request("GET", "/api/status")
        if not isinstance(data, dict):
            raise HearthConnectionError("Unexpected status document")
        return tidy_fault_names(data)

    async def get_timers(self) -> list[dict[str, Any]]:
        """The saved timer list."""
        data = await self._request("GET", "/api/timers")
        if not isinstance(data, list):
            raise HearthConnectionError("Unexpected timer list")
        return data

    async def put_timers(self, timers: list[dict[str, Any]]) -> None:
        """Replace the whole timer list. Raises HearthRequestError with the box's reason if refused."""
        data = await self._request("PUT", "/api/timers", timers)
        if not (isinstance(data, dict) and data.get("ok")):
            raise HearthRequestError("The box did not accept the timers")

    async def command(self, cmd: str, **params: Any) -> bool:
        """Send one command. False means the box accepted the call but queued nothing."""
        data = await self._request("POST", "/api/cmd", {"cmd": cmd, **params})
        return bool(isinstance(data, dict) and data.get("ok"))

    async def reboot(self) -> None:
        """Restart the box."""
        await self._request("POST", "/api/reboot", {})
