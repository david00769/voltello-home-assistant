"""The 'Use curtailed solar' blueprint, run as a real automation in Home Assistant's harness."""

from __future__ import annotations

import shutil
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

BLUEPRINT = Path(__file__).resolve().parents[1] / "blueprints/automation/david00769/use_curtailed_solar.yaml"
CURTAILED = "binary_sensor.voltello_curtailment_active"
STALE = "binary_sensor.voltello_vex_stale"
SOC = "sensor.battery_level"
LOAD = "input_boolean.spare_solar_load"


async def _setup(hass: HomeAssistant, tmp_path: Path, *, curtailed="off", stale="off", soc="90") -> None:
    hass.config.config_dir = str(tmp_path)
    target = tmp_path / "blueprints/automation/david00769"
    target.mkdir(parents=True)
    shutil.copy(BLUEPRINT, target / BLUEPRINT.name)
    hass.states.async_set(CURTAILED, curtailed)
    hass.states.async_set(STALE, stale)
    hass.states.async_set(SOC, soc, {"device_class": "battery", "unit_of_measurement": "%"})
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"spare_solar_load": {}}})
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": {
        "path": f"david00769/{BLUEPRINT.name}",
        "input": {"loads": [LOAD], "battery_soc": SOC},
    }}})
    await hass.async_block_till_done()
    assert hass.states.get("automation.use_curtailed_solar_voltello") is not None or len(
        hass.states.async_entity_ids("automation")) == 1


def _on(hass: HomeAssistant) -> bool:
    return hass.states.get(LOAD).state == "on"


async def _later(hass: HomeAssistant, minutes: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=minutes))
    await hass.async_block_till_done()


async def test_starts_when_curtailed_with_a_nearly_full_battery(hass: HomeAssistant, tmp_path: Path) -> None:
    await _setup(hass, tmp_path, soc="98")
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    assert _on(hass)


async def test_waits_for_the_battery_then_starts(hass: HomeAssistant, tmp_path: Path) -> None:
    # A battery with room takes the spare solar itself: nothing starts until it is nearly full.
    await _setup(hass, tmp_path, curtailed="on", soc="90")
    assert not _on(hass)
    hass.states.async_set(SOC, "97", {"device_class": "battery"})
    await hass.async_block_till_done()
    assert not _on(hass)
    hass.states.async_set(SOC, "98", {"device_class": "battery"})
    await hass.async_block_till_done()
    assert _on(hass)


@pytest.mark.parametrize("stale", ["on", "unavailable"])
async def test_never_starts_on_a_stale_feed(hass: HomeAssistant, tmp_path: Path, stale: str) -> None:
    await _setup(hass, tmp_path, stale=stale, soc="99")
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    assert not _on(hass)


async def test_stops_after_curtailment_has_been_off_for_ten_minutes(hass: HomeAssistant, tmp_path: Path) -> None:
    await _setup(hass, tmp_path, soc="99")
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    assert _on(hass)
    hass.states.async_set(CURTAILED, "unavailable")    # Voltello stops reporting
    await hass.async_block_till_done()
    await _later(hass, 9)
    assert _on(hass)
    await _later(hass, 11)
    assert not _on(hass)


async def test_a_short_gap_in_curtailment_does_not_stop_it(hass: HomeAssistant, tmp_path: Path) -> None:
    await _setup(hass, tmp_path, soc="99")
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    hass.states.async_set(CURTAILED, "off")
    await hass.async_block_till_done()
    await _later(hass, 5)
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    await _later(hass, 15)
    assert _on(hass)


async def test_stops_when_the_battery_falls_below_the_stop_level(hass: HomeAssistant, tmp_path: Path) -> None:
    await _setup(hass, tmp_path, soc="99")
    hass.states.async_set(CURTAILED, "on")
    await hass.async_block_till_done()
    assert _on(hass)
    hass.states.async_set(SOC, "94", {"device_class": "battery"})
    await hass.async_block_till_done()
    await _later(hass, 3)
    assert not _on(hass)
