"""Binary sensors: whether export is limited, whether solar is curtailed, and whether VE-X
has stopped answering."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import VexConfigEntry
from .const import CONF_CURTAILMENT_CONTRACT
from .control_log import curtailment_active
from .entity import VexEntity


async def async_setup_entry(hass: HomeAssistant, entry: VexConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    add([ExportControlActive(coordinator), CurtailmentActive(coordinator), VexStale(coordinator)])


class ExportControlActive(VexEntity, BinarySensorEntity):
    """On while Voltello limits export, whichever plan set the limit.

    By Village Energy's rule, that is when the inverter command has `enableExportControl` true
    and a numeric `exportPSetPoint`.
    """

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "export_control_active")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.export_control_active if self.coordinator.data else None


class CurtailmentActive(VexEntity, BinarySensorEntity):
    """On while the solar plan has set an export limit, so the panels produce less than they could.

    The solar plan is the contract chosen in the options. If none is chosen, any export limit
    counts. The attributes give the contract that set the limit and the allowed export in kW.
    """

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "curtailment_active")

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        return curtailment_active(self.coordinator.data, self.coordinator.entry.options.get(CONF_CURTAILMENT_CONTRACT))

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        return {"contract_id": data.inverter_contract_id, "allowed_export_kw": data.allowed_export_kw} if data else {}


class VexStale(VexEntity, BinarySensorEntity):
    """On during daylight when the last good read is more than 20 minutes old.

    It is off at night by design, because no calls are made then. It stays available when the
    other entities are not, so automations can rely on it.
    """

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "vex_stale")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        daylight, _ = self.coordinator.daylight_and_feed_in()
        return daylight and not self.coordinator.fresh
