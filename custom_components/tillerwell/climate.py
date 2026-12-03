"""The heater as a thermostat, plus the timer and external-temperature services."""

from __future__ import annotations

import math
import uuid
from datetime import date, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, PRECISION_TENTHS, PRECISION_WHOLE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback, async_get_current_platform
from homeassistant.util import dt as dt_util

from .const import (
    ACTIVE_STATES,
    ATTR_FROM,
    ATTR_MINUTES,
    ATTR_PRICE,
    ATTR_TIMERS,
    HEATER_CARE_FIELD,
    MAX_AUTO_TEMP,
    MIN_AUTO_TEMP,
    PRESET_PREHEAT,
    PRESET_THERMOSTAT,
    SERVICE_SET_EXTERNAL_TEMPERATURE,
    SERVICE_SET_FUEL_PRICE,
    SERVICE_SET_RUN_END,
    SERVICE_SET_TIMERS,
    SOURCE,
)
from .coordinator import HearthConfigEntry, HearthCoordinator
from .entity import HearthEntity
from .reasons import ACTION_STOP, ACTION_THERMOSTAT_ON

PARALLEL_UPDATES = 1

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

TIMER_SCHEMA = vol.Schema(
    {
        vol.Optional("id"): cv.string,
        vol.Optional("enabled", default=True): cv.boolean,
        vol.Required("mode"): vol.In(["preheat", "thermostat"]),
        vol.Required("start"): cv.time,
        vol.Required("duration_min"): vol.All(vol.Coerce(int), vol.Range(min=20, max=480)),
        vol.Optional("days", default=[]): vol.All(cv.ensure_list, [vol.In(WEEKDAYS)]),
        vol.Optional("date"): cv.date,
        vol.Optional("low_c", default=19): vol.All(vol.Coerce(int), vol.Range(min=0, max=30)),
        # the set temperature, to the tenth (Hearth 1.77; older firmware keeps the nearest whole degree)
        vol.Optional("high_c", default=22): vol.All(vol.Coerce(float), vol.Range(min=0, max=30)),
        # thermostat timers only (Hearth 1.56): start early so the room is at high_c by the start time. Left out, the
        # box keeps whatever that timer already had, so a list written before this field existed changes nothing
        vol.Optional("warm_by"): cv.boolean,
    }
)


def timer_to_wire(timer: dict[str, Any]) -> dict[str, Any]:
    """Turn a service-friendly timer (start "06:30", days ["mon"]) into the box's format."""
    start = timer["start"]
    date = timer.get("date")
    days = sorted({WEEKDAYS.index(day) + 1 for day in timer["days"]})
    if date is None and not days:
        raise ServiceValidationError("Each timer needs either days or a date")
    # Hearth 1.77 takes the set temperature to the tenth as "high"; high_c stays its nearest whole degree (halves up),
    # which older firmware needs (it refuses anything else), with low_c below it
    high = round(timer["high_c"], 1)
    whole = math.floor(high + 0.5)
    wire = {
        "id": timer.get("id") or str(uuid.uuid4()).upper(),
        "enabled": timer["enabled"],
        "mode": timer["mode"],
        "start_minute": start.hour * 60 + start.minute,
        "duration_min": timer["duration_min"],
        "days": [] if date else days,
        "date": date.isoformat() if date else None,
        "low_c": min(timer["low_c"], whole - 1),
        "high_c": whole,
        "high": high,
    }
    if "warm_by" in timer:
        # warm by exists only for thermostat timers; the box refuses it on a preheat one
        wire["warm_by"] = bool(timer["warm_by"]) and timer["mode"] == "thermostat"
    return wire


async def async_setup_entry(
    hass: HomeAssistant, entry: HearthConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the thermostat and register the entity services."""
    async_add_entities([HearthClimate(entry.runtime_data)])

    platform = async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_SET_TIMERS,
        {vol.Required(ATTR_TIMERS): vol.All(cv.ensure_list, [TIMER_SCHEMA])},
        "async_set_timers",
    )
    platform.async_register_entity_service(
        SERVICE_SET_EXTERNAL_TEMPERATURE,
        {vol.Required(ATTR_TEMPERATURE): vol.Coerce(float)},
        "async_set_external_temperature",
    )
    platform.async_register_entity_service(
        SERVICE_SET_FUEL_PRICE,
        {
            vol.Required(ATTR_PRICE): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
            vol.Optional(ATTR_FROM): cv.date,
        },
        "async_set_fuel_price",
    )
    platform.async_register_entity_service(
        SERVICE_SET_RUN_END,
        {vol.Required(ATTR_MINUTES): vol.All(vol.Coerce(int), vol.Range(min=0, max=1440))},
        "async_set_run_end",
    )


class HearthClimate(HearthEntity, ClimateEntity):
    """The thermostat: Heat arms the box's Auto mode, Off stops the heater.

    Like the Comfort Controller set to `high - 1` (RoamOS 1.0038 on): the first run after Heat
    starts at or below `high - 1`, later runs start at `low`, and every run goes on to `high`.
    The range is exactly where the heater starts and stops; `auto_start_at` reports the next start.
    """

    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    # The pre-2026.11 name. Only CI needs it: pytest-homeassistant-custom-component still ships 2026.10.
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _base_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF
    )
    _attr_preset_modes = [PRESET_PREHEAT, PRESET_THERMOSTAT]
    _attr_min_temp = MIN_AUTO_TEMP
    _attr_max_temp = MAX_AUTO_TEMP
    # tenths of a degree (Hearth 1.76 keeps the set temperature to 0.1; older firmware already took fractions)
    _attr_target_temperature_step = 0.1

    def __init__(self, coordinator: HearthCoordinator) -> None:
        super().__init__(coordinator, "thermostat")
        # The main entity of the device takes the device's name.
        self._attr_translation_key = None

    @property
    def _running(self) -> bool:
        return self.status.get("state") in ACTIVE_STATES

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """Preset (preheat / thermostat) from Hearth 1.68, which can switch a running heater with no stop."""
        if self.coordinator.run_mode_supported:
            return self._base_features | ClimateEntityFeature.PRESET_MODE
        return self._base_features

    @property
    def preset_mode(self) -> str | None:
        """What kind of run is going: preheat (stops on its time) or thermostat (stops at the set temperature)."""
        mode = self.status.get("run_mode")
        return mode if self._running and mode in (PRESET_PREHEAT, PRESET_THERMOSTAT) else None

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Switch the running heater between preheat and thermostat. The burner keeps going: no stop, no restart."""
        if preset_mode not in (PRESET_PREHEAT, PRESET_THERMOSTAT):
            raise ServiceValidationError(f"Unknown preset {preset_mode}")
        if not self._running:
            raise ServiceValidationError(
                "The heater is not running. Preheat and thermostat switch a run that is going; "
                "to start one, use Heat or the Preheat button."
            )
        await self.coordinator.async_command("run_mode", mode=preset_mode, source=SOURCE)

    @property
    def hvac_mode(self) -> HVACMode:
        """Heat while Auto is armed or the heater is running, otherwise Off."""
        return HVACMode.HEAT if self.status.get("auto_enabled") or self._running else HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        """What the burner is doing."""
        if self.status.get("burner_active"):
            return HVACAction.HEATING
        return HVACAction.IDLE if self.hvac_mode == HVACMode.HEAT else HVACAction.OFF

    @property
    def native_current_temperature(self) -> float | None:
        """The temperature the box's thermostat is using (external sensor if set, else the controller's)."""
        value = self.status.get("effective_temp")
        return self.status.get("cabin_temp") if value is None else value

    @property
    def precision(self) -> float:
        """Tenths from a Home Assistant sensor; the controller only reports whole degrees. A set temperature in
        tenths (19.2) always shows tenths, or Home Assistant would round it to a whole degree."""
        high = self.status.get("auto_high")
        fractional = isinstance(high, (int, float)) and abs(high - round(high)) >= 0.05
        return PRECISION_TENTHS if self.status.get("external_temp_active") or fractional else PRECISION_WHOLE

    @property
    def native_target_temperature(self) -> float | None:
        """The set temperature: the top of the box's range, where each run stops."""
        return self.status.get("auto_high")

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the one temperature to keep. The box's range sits just below it."""
        high = kwargs.get(ATTR_TEMPERATURE)
        if high is None:
            raise ServiceValidationError("Give a temperature")
        # hyst_min + hyst_max is the narrowest range the box accepts: 1° with Heater Care (firmware 1.47, which
        # reports 0.5 + 0.5), which lowers the bottom of the working range itself. The low end sits that far below.
        gap = (self.status.get("hyst_min") or 0.5) + (self.status.get("hyst_max") or 0.5)
        if high < gap:
            raise ServiceValidationError(f"The temperature must be at least {gap:g}°")
        high = round(high, 1)
        low = round(high - gap, 1)
        if HEATER_CARE_FIELD in self.status:
            # no way to ask "let it finish?" here: a run inside its 30 minutes finishes them (the box's default)
            await self.coordinator.async_command("auto_range", low=low, high=high, source=SOURCE)
        else:
            await self.coordinator.async_command("auto_range", low=low, high=high)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Heat arms Auto; Off switches Auto off and stops the heater."""
        if hvac_mode == HVACMode.HEAT:
            await self.coordinator.async_act(
                ACTION_THERMOSTAT_ON, lambda: self.coordinator.async_command("auto", enabled=True)
            )
        else:
            await self.coordinator.async_act(ACTION_STOP, self.coordinator.async_stop)

    async def async_set_timers(self, timers: list[dict[str, Any]]) -> None:
        """Entity service: replace the box's whole timer list."""
        await self.coordinator.async_set_timers([timer_to_wire(timer) for timer in timers])

    async def async_set_fuel_price(self, price: float, from_date: date | None = None) -> None:
        """Entity service: the diesel price per litre, from a date up to a year back (Hearth 1.63 reprices the log)."""
        if from_date is None:
            await self.coordinator.async_command("fuel_price", value=price)
            return
        today = dt_util.now().date()
        if from_date > today or from_date < today - timedelta(days=365):
            raise ServiceValidationError("The date must be today or up to a year back.")
        await self.coordinator.async_command("fuel_price", value=price, **{"from": from_date.isoformat()})

    async def async_set_run_end(self, minutes: int) -> None:
        """Entity service (Hearth 1.74, `run_end`): the run going ends this many minutes from now. Moves a running
        timer's end, sets or changes the thermostat's run time (0 removes it), or gives a preheat more time. The box
        still never stops a run inside Heater Care's minimum run."""
        await self.coordinator.async_command("run_end", minutes=minutes)

    async def async_set_external_temperature(self, temperature: float) -> None:
        """Entity service: tell the box the room temperature (used for 90 s)."""
        await self.coordinator.async_command("external_temp", value=temperature)


if not hasattr(ClimateEntity, "native_current_temperature"):
    # Home Assistant before 2026.11 reads the old names (the test package still ships 2026.10.4). From 2026.11 they
    # are worked out from the native ones, with unit conversion, so they are only filled in here on older versions.
    HearthClimate.current_temperature = property(lambda self: self.native_current_temperature)  # type: ignore[assignment]
    HearthClimate.target_temperature = property(lambda self: self.native_target_temperature)  # type: ignore[assignment]
