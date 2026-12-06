"""A read-only client for Village Energy's VE-X customer API.

Every call is an HTTP GET that carries the API key in a header named exactly `apiKey`. The
exact capitalisation matters: VE-X once compared the header name case-sensitively, and
aiohttp sends the name as written. The paths and the "security context" segment follow
Village Energy's published OpenAPI description (its "Customer Authorisation" endpoints).
"""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT_S


class VexError(Exception):
    """VE-X did not answer usefully (network, 5xx, 429, bad JSON)."""


class VexAuthError(VexError):
    """VE-X refused the key or the customer (401/403)."""


class VexClient:
    """The three calls this integration needs: list service points, list equipment, read detail."""

    def __init__(self, session: aiohttp.ClientSession, base_url: str, api_key: str, customer_id: str) -> None:
        self._session = session
        self._base = base_url.rstrip("/")
        self._key = api_key
        self._ctx = f"Voltello/CUSTOMERS/Individual/{customer_id}"
        self._customer_id = customer_id

    async def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        """Make one GET request and return the decoded JSON, or raise VexError or VexAuthError."""
        try:
            async with self._session.get(
                self._base + path, params=params, headers={"apiKey": self._key, "Accept": "*/*"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_S),
            ) as resp:
                if resp.status in (401, 403):
                    raise VexAuthError(f"VE-X refused the request ({resp.status})")
                if resp.status != 200:
                    raise VexError(f"VE-X answered {resp.status}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise VexError(str(err) or type(err).__name__) from err

    async def service_points(self) -> dict[str, Any]:
        """List the customer's service points (sites). Used during setup."""
        return await self._get(f"/get/customer/energy/electricity/servicepoints/{self._ctx}",
                               {"customerId": self._customer_id})

    async def der(self, service_point_id: str) -> dict[str, Any]:
        """List a site's equipment (inverter, battery, meter). Used during setup."""
        return await self._get(f"/get/customer/energy/electricity/servicepoints/{service_point_id}/der/{self._ctx}",
                               {"servicePointId": service_point_id})

    async def detail(self, service_point_id: str) -> dict[str, Any]:
        """Read a site's detail, including its control log. This is the call made while polling."""
        return await self._get(f"/get/customer/energy/electricity/servicepoints/{service_point_id}/{self._ctx}",
                               {"servicePointId": service_point_id, "includeControlLogInfo": "true"})
