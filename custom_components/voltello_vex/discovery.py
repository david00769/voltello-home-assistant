"""Find a site's service points and equipment in VE-X's answers, so nobody types ids.

This module has no Home Assistant imports, so it can be tested on its own.

The service-point list gives the customer's sites. The equipment ("DER") call gives each
site's endpoints with their types in `endPointType`: smartInverter, battery or smartMeter.
The customer API has no call that lists contracts, so the integration learns them from the
control log instead, from the `triggerById` field of each command.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def service_point_ids(listing: dict[str, Any]) -> list[str]:
    """The service point ids in a service-point listing, ignoring anything malformed."""
    points = ((listing or {}).get("data") or {}).get("servicePoints") or []
    return [p["servicePointId"] for p in points if isinstance(p, dict) and p.get("servicePointId")]


@dataclass
class Endpoints:
    """The site's inverter, battery and meter endpoint ids. Any of them may be missing."""

    inverter: str | None = None
    battery: str | None = None
    meter: str | None = None


def endpoints(der: dict[str, Any]) -> Endpoints:
    """Pick out the inverter, battery and meter from an equipment listing."""
    found = Endpoints()
    items = [e for e in (((der or {}).get("data") or {}).get("endPoints") or []) if isinstance(e, dict)]
    inverters = [e for e in items if e.get("endPointType") == "smartInverter"]
    # If there is more than one inverter, prefer the one VE-X can control, because that is the
    # one export limits are sent to.
    inverters.sort(key=lambda e: not e.get("control"))
    if inverters:
        found.inverter = inverters[0].get("endPointId")
    found.battery = next((e.get("endPointId") for e in items if e.get("endPointType") == "battery"), None)
    found.meter = next((e.get("endPointId") for e in items if e.get("endPointType") == "smartMeter"), None)
    return found
