"""Constants for the Tillerwell Hearth integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "tillerwell"

CONF_EXTERNAL_TEMP_ENTITY = "external_temperature_entity"

MANUFACTURER = "Tillerwell"
# Product names (2026-11-23): the add-on box and the replacement controller.
# /api/info "dial" (firmware 1.88+) tells them apart.
MODEL = "Hearth Link"
MODEL_DIAL = "Hearth Dial"

# The box serves plain HTTP on port 80 and is cheap to poll (the iOS app polls every 2 s).
SCAN_INTERVAL = timedelta(seconds=5)
# Slow-changing data is read less often than the status document.
INFO_INTERVAL = timedelta(minutes=1)
TIMERS_INTERVAL = timedelta(minutes=1)
# Today's fuel by power level (GET /api/fuel/day, Hearth 1.64): the box counts it by the minute.
FUEL_DAY_INTERVAL = timedelta(minutes=5)
FUEL_DAY_FIRMWARE = 10064  # RoamOS 1.0064 as a number
# Run history and heater health (GET /api/runs, Hearth 1.82): the newest runs, read every two minutes.
RUNS_INTERVAL = timedelta(minutes=2)
RUNS_FIRMWARE = 10082
RUN_PHASES = ("starting", "low", "middle", "high", "cooling", "pump", "other")
RUN_SOURCES = ("unknown", "controller", "auto", "timer", "frost", "preheat")
RUN_ENDS = (
    "none",
    "top",
    "user",
    "external",
    "ceiling",
    "fault",
    "no_reading",
    "heater",
    "timer_ended",
    "thermostat_off",
)
# Switching a running heater between preheat and thermostat with no stop (`run_mode`, Hearth 1.68)
RUN_MODE_FIRMWARE = 10068
PRESET_PREHEAT = "preheat"
PRESET_THERMOSTAT = "thermostat"
FUEL_LEVELS = ("starting", "low", "middle", "high")
# The box only trusts an external temperature for 90 s, so refresh well inside that.
EXTERNAL_TEMP_REFRESH = timedelta(seconds=30)
# Stop forwarding a sensor that has not reported for this long (Home Assistant keeps showing its last value), so
# the box drops it after 90 s and uses the controller. Timed from the sensor's last report, not its last change: a
# working sensor in a room that is holding steady reports the same value and is never dropped.
EXTERNAL_TEMP_SILENT = timedelta(minutes=60)
# Do not hammer the box with clock fixes while it is refusing them.
CLOCK_SYNC_RETRY = timedelta(seconds=60)
# While the box does not answer, look for it on the network this often: a restart can bring it back on a new address.
REDISCOVER_INTERVAL = timedelta(seconds=30)

# `state` values reported by the firmware.
STATE_IDLE = "idle"
STATE_RUNNING = "running"
STATE_LATE_RUN = "late-run"
STATE_COOLDOWN = "cooldown"
STATE_FINAL_SHUTDOWN = "final-shutdown"
STATES = [STATE_IDLE, STATE_RUNNING, STATE_LATE_RUN, STATE_COOLDOWN, STATE_FINAL_SHUTDOWN]
ACTIVE_STATES = (STATE_RUNNING, STATE_LATE_RUN)
# `power_level` values: the fuel estimate's levels, from the heater's state/substate.
POWER_LEVELS = ["off", "starting", "low", "middle", "high"]
FUEL_RATE_LEVELS = ("starting", "low", "middle", "high")

# Limits the firmware enforces (components/at_app/at_app.c).
MIN_AUTO_TEMP = 0
MAX_AUTO_TEMP = 30
MIN_PREHEAT_MINUTES = 1
MAX_PREHEAT_MINUTES = 600
MAX_FREEZE_TARGET = 10
MAX_FUEL_PRICE = 100
MIN_FUEL_FACTOR = 0.2
MAX_FUEL_FACTOR = 5
MAX_FUEL_RATE = 5
MAX_TANK_LITRES = 2000

# Heater Care (firmware 1.47): the status carries a `thermo` object; commands say who sent them, for the box's
# early-stop log.
HEATER_CARE_FIELD = "thermo"
SOURCE = "home_assistant"

SERVICE_SET_TIMERS = "set_timers"
SERVICE_SET_EXTERNAL_TEMPERATURE = "set_external_temperature"
SERVICE_SET_FUEL_PRICE = "set_fuel_price"
SERVICE_SET_RUN_END = "set_run_end"
ATTR_TIMERS = "timers"
ATTR_PRICE = "price"
ATTR_FROM = "from_date"
ATTR_MINUTES = "minutes"

# Firmware 1.103 (docs/RECOVERY.md): the status carries a `recovery` object. After three bad restarts in a row the box
# runs in safe mode: the heater's own controller works, Hearth's thermostat and timers are off, and every command that
# would start, stop or set the heater, a timer or the thermostat is refused with `safe_mode`.
RECOVERY_FIELD = "recovery"
# Hearth 1.105: how the last firmware update the box downloaded itself went (`last_update` in the status)
LAST_UPDATE_FIELD = "last_update"
UPDATE_RESULTS = ["installed", "failed"]
RESTART_REASONS = ["power_on", "brownout", "update", "user", "health", "panic", "watchdog", "rollback"]
# What the user sees when the box refuses with these reasons (the error is the box's reason code, not text).
SAFE_MODE_MESSAGE = (
    "Hearth is in safe mode: the heater works from its own controller, and Hearth's thermostat and timers are off "
    "until it recovers"
)
NOT_SAFE_MODE_MESSAGE = "Hearth is not in safe mode, so there is nothing to leave"
REFUSAL_MESSAGES = {"safe_mode": SAFE_MODE_MESSAGE, "not_safe_mode": NOT_SAFE_MODE_MESSAGE}
