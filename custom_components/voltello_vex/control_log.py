"""Read VE-X's control log and work out the values the entities show.

This module has no Home Assistant imports, so it can be tested on its own.

Village Energy's rule (support ticket #6097): export control is on when the inverter
command's `enableExportControl` is true and its `exportPSetPoint` is a number. That number,
which VE-X sends as a string such as "0.05", is the allowed export in kW. In `currentPower`,
VE-X counts generation as negative.

Voltello repeats a routine inverter command, "DER set from X kW to max output", all day when
nothing is limited. It has `enableExportControl` false, so by the rule above it is correctly
not an export limit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


def _number(value: Any) -> float | None:
    """A finite float from a number or a numeric string, or None for anything else."""
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def has_control_log(detail: Any) -> bool:
    """Whether an answer is usable: `data.controlLogInfo.endPoints` must be a list.

    The list may be empty, which means there are no commands in force. An answer of any other
    shape, including a successful HTTP response whose body reports an error, is treated as a
    failed call rather than as "no commands".
    """
    if not isinstance(detail, dict):
        return False
    info = (detail.get("data") or {}).get("controlLogInfo") if isinstance(detail.get("data"), dict) else None
    return isinstance(info, dict) and isinstance(info.get("endPoints"), list)


def curtailment_active(state: "ControlState", contract_id: str | None) -> bool:
    """Whether an export limit is in force that was set by the solar plan.

    The customer API does not say what each contract is for, so the user names the solar
    plan's contract in the options, which list the contracts seen in the control log. When
    no contract is named, any export limit counts. That is right for the usual case, where
    only the solar plan ever limits export.
    """
    if not state.export_control_active:
        return False
    return contract_id in (None, "") or state.inverter_contract_id == contract_id


def end_points(detail: dict[str, Any]) -> list[dict[str, Any]]:
    """The control-log entries exactly as VE-X sent them, ignoring anything that is not a dict.

    The raw entries are kept unchanged so that recorded history can be read later in the same
    shape as VE-X's documentation.
    """
    info = ((detail or {}).get("data") or {}).get("controlLogInfo") or {}
    entries = info.get("endPoints") or []
    return [e for e in entries if isinstance(e, dict)]


@dataclass
class ControlState:
    """The commands in force, as the entities show them. Power values are in kW."""

    inverter_command_start: str | None = None
    export_control_active: bool = False
    allowed_export_kw: float | None = None
    inverter_current_power_kw: float | None = None
    inverter_power_setpoint_kw: float | None = None
    inverter_contract_id: str | None = None
    inverter_summary: str | None = None
    battery_mode: str | None = None
    battery_power_setpoint_kw: float | None = None
    battery_soc_discharge_threshold: float | None = None
    battery_contract_id: str | None = None
    end_points: list[dict[str, Any]] = field(default_factory=list)


def summarize(detail: dict[str, Any], inverter_id: str | None, battery_id: str | None) -> ControlState:
    """Work out the entity values from a detail answer.

    The inverter and battery commands are found by the endpoint ids discovered at setup. If
    an id is unknown or missing, the first command of the matching kind is used instead.
    """
    entries = end_points(detail)
    by_id = {e.get("endPointId"): e for e in entries}
    inverter = by_id.get(inverter_id) or next((e for e in entries if e.get("controlAction") == "controlInverter"), None)
    battery = by_id.get(battery_id) or next((e for e in entries if e.get("controlAction") == "controlBattery"), None)
    state = ControlState(end_points=entries)
    if inverter:
        limit = _number(inverter.get("exportPSetPoint"))
        enabled = inverter.get("enableExportControl") in (True, 1, "1", "true", "True")
        state.inverter_command_start = inverter.get("start")
        state.export_control_active = bool(enabled and limit is not None)
        state.allowed_export_kw = limit if state.export_control_active else None
        state.inverter_current_power_kw = _number(inverter.get("currentPower"))
        state.inverter_power_setpoint_kw = _number(inverter.get("pSetPoint"))
        state.inverter_contract_id = inverter.get("triggerById")
        state.inverter_summary = inverter.get("summaryText")
    if battery:
        state.battery_mode = battery.get("batteryMode")
        state.battery_power_setpoint_kw = _number(battery.get("pSetPoint"))
        state.battery_soc_discharge_threshold = _number(battery.get("socDischargeThres"))
        state.battery_contract_id = battery.get("triggerById")
    return state
