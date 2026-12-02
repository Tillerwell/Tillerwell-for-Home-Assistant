"""Binary sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import RECOVERY_FIELD
from .coordinator import HearthConfigEntry, HearthCoordinator
from .entity import HearthEntity, iso

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HearthBinarySensorDescription(BinarySensorEntityDescription):
    """A boolean field of the status document."""

    field: str | None = None
    # Only filled by extended telemetry: unavailable until the heater actually sends it.
    extended: bool = False
    # Worked out from several fields instead of read from one; unavailable when it returns None.
    value_fn: Callable[[dict[str, Any]], bool | None] | None = None
    # Unavailable on firmware whose status does not carry this field at all.
    required_field: str | None = None


def _recovery(status: dict[str, Any]) -> dict[str, Any]:
    """The restart and safe mode object (firmware 1.103), empty on older firmware."""
    recovery = status.get(RECOVERY_FIELD)
    return recovery if isinstance(recovery, dict) else {}


def _safe_mode(status: dict[str, Any]) -> bool | None:
    """Firmware 1.103: the box runs in safe mode after three bad restarts; unknown without a recovery object."""
    recovery = status.get(RECOVERY_FIELD)
    if not isinstance(recovery, dict) or "safe_mode" not in recovery:
        return None
    return bool(recovery["safe_mode"])


def _locked(status: dict[str, Any]) -> bool | None:
    """Locked out after repeated failed starts or overheating: state 1, substate 1 ("locked" in the vendor's table)."""
    if status.get("state_raw") is None:
        return None
    return status.get("state_raw") == 1 and status.get("substate") == 1


def _fault_held(status: dict[str, Any]) -> bool | None:
    """Firmware 1.80: a fault the box is holding until someone clears it (the heater drops its own code at the next
    start); unknown on older firmware, which has no fault_held at all."""
    if "fault_held" not in status:
        return None
    return status["fault_held"] is not None


def _thermo_flag(key: str) -> Callable[[dict[str, Any]], bool | None]:
    """A flag from the Heater Care object (firmware 1.47); unknown on older firmware."""

    def read(status: dict[str, Any]) -> bool | None:
        thermo = status.get("thermo")
        return bool(thermo.get(key)) if isinstance(thermo, dict) else None

    return read


def _draught(status: dict[str, Any]) -> bool | None:
    """Firmware 1.102: the room sensor fell fast, so a door or window looks open. Off when the box reports none;
    unknown on older firmware, which has no draught key at all."""
    thermo = status.get("thermo")
    if not isinstance(thermo, dict) or "draught" not in thermo:
        return None
    return isinstance(thermo["draught"], dict)


BINARY_SENSORS: tuple[HearthBinarySensorDescription, ...] = (
    # Hearth 1.103: the box failed three restarts in a row. The heater's own controller still works; Hearth's thermostat
    # and timers are off and the box refuses any command that would start, stop or set the heater. Unavailable before.
    HearthBinarySensorDescription(
        key="safe_mode",
        translation_key="safe_mode",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        required_field=RECOVERY_FIELD,
        value_fn=_safe_mode,
    ),
    # Heater Care: the room sensor has not changed for 15 min while heating, so the controller's reading is used;
    # and no usable temperature at all (a run then stops at the end of its minimum run).
    HearthBinarySensorDescription(
        key="heater_care_sensor_stuck",
        translation_key="heater_care_sensor_stuck",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_thermo_flag("sensor_stuck"),
    ),
    HearthBinarySensorDescription(
        key="heater_care_no_reading",
        translation_key="heater_care_no_reading",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_thermo_flag("no_reading"),
    ),
    # Hearth 1.102: a quick fall in the room sensor looks like a door or window left open. Hearth is guessing from the
    # temperature, not reading a door contact, so there is no device class (On / Off, not Open / Closed). On for the
    # whole draught; an idle heater's start waits (hold_left_s), a run already burning carries on.
    HearthBinarySensorDescription(
        key="heater_care_draught",
        translation_key="heater_care_draught",
        value_fn=_draught,
    ),
    HearthBinarySensorDescription(
        key="fault_active", translation_key="fault_active", device_class=BinarySensorDeviceClass.PROBLEM
    ),
    HearthBinarySensorDescription(
        key="locked", translation_key="locked", device_class=BinarySensorDeviceClass.PROBLEM, value_fn=_locked
    ),
    HearthBinarySensorDescription(
        key="fault_held",
        translation_key="fault_held",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_fault_held,
    ),
    HearthBinarySensorDescription(
        key="burner_active", translation_key="burner_active", device_class=BinarySensorDeviceClass.HEAT
    ),
    HearthBinarySensorDescription(
        key="heater_seen",
        translation_key="heater_seen",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HearthBinarySensorDescription(
        key="controller_seen",
        translation_key="controller_seen",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HearthBinarySensorDescription(
        key="stale",
        translation_key="stale",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HearthBinarySensorDescription(
        key="standalone", translation_key="standalone", entity_category=EntityCategory.DIAGNOSTIC
    ),
    HearthBinarySensorDescription(
        key="clock_ok", translation_key="clock_ok", entity_category=EntityCategory.DIAGNOSTIC
    ),
    HearthBinarySensorDescription(
        key="external_temp_active",
        translation_key="external_temp_active",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HearthBinarySensorDescription(
        key="extended_active",
        translation_key="extended_active",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    HearthBinarySensorDescription(
        key="ext_glow_plug",
        translation_key="ext_glow_plug",
        device_class=BinarySensorDeviceClass.HEAT,
        extended=True,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HearthConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(HearthBinarySensor(coordinator, description) for description in BINARY_SENSORS)


class HearthBinarySensor(HearthEntity, BinarySensorEntity):
    """A yes/no value from the box."""

    entity_description: HearthBinarySensorDescription

    def __init__(self, coordinator: HearthCoordinator, description: HearthBinarySensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """True, False, or None when the box has not reported it."""
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self.status)
        value = self.status.get(self.entity_description.field or self.entity_description.key)
        return None if value is None else bool(value)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Why safe mode began and when it next tries again; the draught's size and how long the thermostat is still
        holding off, and how the last one ended."""
        if self.entity_description.key == "safe_mode":
            recovery = _recovery(self.status)
            return {
                "reason": recovery.get("safe_reason"),
                "since": iso(recovery.get("safe_since")),
                "retry_at": iso(recovery.get("retry_at")),
                "bad_restarts": recovery.get("bad_boots"),
            }
        if self.entity_description.key != "heater_care_draught":
            return None
        thermo = self.status.get("thermo")
        if not isinstance(thermo, dict) or "draught" not in thermo:
            return None
        draught = thermo["draught"] if isinstance(thermo["draught"], dict) else {}
        return {
            "fall": draught.get("fall"),
            "reference_temperature": draught.get("ref"),
            "since_s": draught.get("since_s"),
            "hold_left_s": draught.get("hold_left_s"),
            "last_ended": thermo.get("draught_last"),
        }

    @property
    def available(self) -> bool:
        """Extended telemetry is unavailable, not unknown, until the heater sends it."""
        if not super().available:
            return False
        if self.entity_description.required_field and self.entity_description.required_field not in self.status:
            return False
        return not self.entity_description.extended or bool(self.status.get("extended_active"))
