# Tillerwell for Home Assistant

Control an Autoterm diesel heater from Home Assistant through a **Tillerwell Hearth** box, locally over your Wi-Fi. No cloud, no account.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Tillerwell&repository=Tillerwell-for-Home-Assistant&category=integration)

*Hearth is a Tillerwell product. It works with Autoterm heaters and is not made by or affiliated with Autoterm.*

## What you get

| Entity | What it does |
|---|---|
| **Thermostat** (`climate`) | Heat arms the box's Auto thermostat, Off stops the heater. One set temperature: each run heats up to it, and the next starts about a degree below. Shows the temperature the box is using and whether the burner is on |
| **Heater** (switch) | On starts a timed preheat of the saved duration, off stops the heater properly |
| **Start preheat / Start thermostat / Water pump only / Stop** (buttons) | One-shot commands. *Water pump only* runs the coolant circulation pump without burning, for the *Water pump run time* (number, Hearth firmware 1.43; 40 minutes before). It was called *Ventilate* before 1.6.0, wrongly. Stop always sends a stop, so it also ends a prime or a fan test |
| **Prime fuel** (button), **Fan test** (button, configuration) | Prime pushes diesel through without lighting, to clear the air after the tank ran dry; Fan test spins the blower on its own. Press Stop when done. Only while the heater is off and the thermostat is off. Needs Hearth firmware 1.43 |
| **Heater coolant target** (number), **Heater water pump in standby** (switch) | The heater's own settings, changed in the heater itself: where it stops burning and waits during a preheat, and whether the water pump runs while it waits. *Unavailable* until Read heater info has been pressed once. Needs Hearth firmware 1.43 |
| **Heater's last recorded fault** | The newest entry of the heater's own fault history, with the whole history (up to ten, newest first) as the `faults` attribute. Needs Hearth firmware 1.43 and a Read heater info |
| **State, Coolant temperature, Controller temperature, Thermostat temperature, Run time** | Live status |
| **Battery voltage** | The supply voltage the heater reports, always on (exact value from extended telemetry when that is switched on) |
| **Fuel used, Fuel cost** (total and today), **Fuel rate** | Estimated diesel use, see below. Needs RoamOS 1.0011 or later on the box |
| **Fuel today, starting / low / middle / high**, **Fuel cost today, starting / low / middle / high** | Today's fuel and its cost at each power level, read every 5 minutes. Each level's cost is its share of the day's fuel at the price that applied that day. Needs Hearth firmware 1.64 |
| **Fuel in tank** (number), **Tank level** (%), **Tank size** (number), **Tank filled to the top** (button) | What's left in the tank: the level you set, less the estimate since. Needs RoamOS 1.0012 or later |
| **Power level, Heater mode, Burner hours, Starts** | What the heater says it is doing, and how much it has run (hours at low, middle and high are diagnostics) |
| **Fuel price, Fuel calibration factor** (numbers) | Price per litre in your Home Assistant currency, and the estimate's correction. The four fuel rates are there too, disabled by default |
| **Battery used, Battery used today, Battery used this run, Battery draw**, **Battery calibration factor** (number) | Estimated amp-hours and watts the heater takes from the battery, see below. Needs Hearth firmware 1.62 |
| **Last start or stop** | Why the last start or stop from Home Assistant did, or did not, happen, in plain words: the box's reason when it refused (Heater Care's minimum run and rest), or what the heater does next when it accepted ("Thermostat on. The room is 18.2°, at or below the 19.5° start point, but the heater is resting for another 14 s..."). Attributes: `action`, `result` (done, waiting, refused, failed), `heater_care`, `at` |
| **Fault, Last fault** and a **Fault** problem sensor | Heater fault names as reported by the heater |
| **Heater locked** (problem sensor), **Unlock heater** (button) | The heater locks itself after repeated failed starts or overheating; Unlock clears it once you've fixed the cause. The box only takes it while the heater is off. Needs Hearth firmware 1.42 |
| **Read heater info** (button) and the **Heater …** diagnostics | Asks the heater for its own settings and lifetime report: its coolant target, its firmware, starts, failed lights and running time (time on high, middle and low, second tries and power cuts are disabled by default). *Unavailable* until you press the button once; the box also picks up the settings when the controller reads them at power-up. Read only. Needs Hearth firmware 1.42; the report's layout is not yet checked against a real heater |
| **Next timer, Last timer event, Timers** | The schedule stored on the box |
| **Run ends** | When the run going ends: a running timer's end, or the thermostat's run time (Hearth firmware 1.74). Unknown when neither is set |
| **Prevent freezing** (switch + target) | Starts the heater at the frost floor even if you pressed Stop |
| **Turn off once warm** (switch, Hearth 1.78) | With the thermostat on, it turns off when the room reaches the set temperature instead of starting again as it cools. Unavailable with the thermostat off or a timer running |
| **Preheat duration** (number) | The box's saved setting. From Hearth firmware 1.79 a preheat runs its whole duration and shuts down when the time is up; the heater itself holds the coolant at its own coolant target (Heater coolant target) meanwhile. The separate Preheat coolant limit was removed in 1.18.0 |
| **Set temperature** | The thermostat's set temperature as a sensor, so Home Assistant keeps it in long-term statistics and you can chart it against the room for as long as you like |
| **Draught detected** (Hearth 1.102) | On while the room sensor has fallen fast, so a door or window looks open. A start waits (see `hold_left_s`) only if the heater is idle; a run already burning carries on. Attributes: `fall`, `reference_temperature`, `since_s`, `hold_left_s` and `last_ended` (recovered, settled or timed_out). *Unknown* before firmware 1.102 |
| **Start look-ahead** (diagnostic, Hearth 1.102) | How far the thermostat's start point has been raised to allow for the room still falling after a start. *Unknown* before firmware 1.102 |
| **Safe mode** (problem sensor), **Last restart**, **Bad restarts**, **Leave safe mode** (button) | Hearth firmware 1.103 watches itself and restarts if it fails. After three bad restarts in a row it runs in safe mode (see below). *Safe mode* is on while it does; its attributes are `reason`, `since`, `retry_at` and `bad_restarts`. *Last restart* says why the box last restarted (power on, low voltage, update, restarted by request, health check, crash, watchdog or rolled back), with `detail`, `at` and `ran_for_s` (how long it had been up) as attributes. *Bad restarts* counts the failed restarts in a row and is disabled by default. *Leave safe mode* asks the box to try normal running again and is only available while it is in safe mode. All *Unavailable* before firmware 1.103 |
| **Last update** | Hearth firmware 1.105 keeps a record of the last firmware update the box downloaded itself: *Installed* or *Failed*, with `version`, `tries`, `resumed` (a broken download carried on from where it stopped), `error`, `at` and `failed_tries` as attributes. Each failed try lists its `step` (`begin`, `memory`, `no header`, `broke off`, `bad hash`), the error name, the bytes downloaded and the free memory in KB, so a slow or failed update can be explained afterwards. *Unknown* until the box has updated itself once; *Unavailable* before firmware 1.105 |
| **Next start temperature** | The cabin temperature the thermostat's next start happens at. Needs RoamOS 1.0038 or later; *Unavailable* before that |
| **Bypass, Use external temperature** (switches) | Bypass makes the box relay only and never send a command |
| Diagnostics | Heater and controller link, stale data, Wi-Fi signal, clock set, running without controller, last command; line errors, unanswered commands and box uptime are disabled by default |
| Extended telemetry (off by default) | Flame, board and overheat temperatures, fuel pump, output. Enable the *Extended telemetry probing* switch on the box first (experimental). These show *Unavailable* until the heater actually answers; many heaters on a live controller bus never do |

Everything is polled from the box every 5 seconds. When there is nothing to report, Fault shows *No fault* and the notes and Last command show *None*. Buttons show *Unknown* until first pressed, which is how Home Assistant shows every button.

## Safe mode

If a Hearth box keeps failing, it stops trying to be clever. From firmware 1.103, after three bad restarts in a row it starts in safe mode and stays there until a different firmware is installed, you press *Leave safe mode*, or six hours pass and it tries again. In safe mode the heater's own controller works exactly as if Hearth were not fitted, but Hearth's thermostat and timers are off, and the box refuses every command that would start, stop or set the heater, a timer or the thermostat. Home Assistant then shows "Hearth is in safe mode: the heater works from its own controller, and Hearth's thermostat and timers are off until it recovers" instead of a generic failure. The *Safe mode* sensor tells you why and when the box will next try again.

## Install with HACS

1. In HACS, open the menu (three dots) and choose **Custom repositories**.
2. Add `https://github.com/Tillerwell/Tillerwell-for-Home-Assistant` with the category **Integration**.
3. Find **Tillerwell Hearth** in HACS, download it, and **restart Home Assistant**.

Or use the button at the top of this page.

Manual install: copy `custom_components/tillerwell` into `config/custom_components/` and restart.

Needs Home Assistant 2026.11 or newer.

## Set up

First get the box onto your Wi-Fi (the Tillerwell app, or the box's own `Hearth-xxxxxx` setup network). Then:

- **Discovery:** the box announces itself, so Home Assistant offers it under *Settings → Devices & services*. Click **Add**. Choosing *Add integration → Tillerwell Hearth* also scans your network for a few seconds and lists any boxes it finds.
- **By hand:** if nothing is found (or you pick *Enter an address instead*), enter the box's address: its name ending in `.local` (for example `hearth-a1b2c3.local`) or its IP address. If the box comes back on a new address (a new DHCP lease, or a new `.local` name after you rename it in the app), the integration finds it on the network by itself within about 30 seconds. *Reconfigure* on the integration sets an address by hand.

The device takes the name you gave the box in the Tillerwell app, and follows it when you rename it there. A name you type for it in Home Assistant wins.
- The integration does not support the box's **web password**. Leave it unset on the box.

## Fuel and cost

From Hearth firmware 1.82 the box counts fuel from the heater's own fuel pump: it keeps the heater's detailed readings on all the time and multiplies the pump's strokes by the heater's spec figure for each stroke. Older firmware estimates: time at each power level times a litres-per-hour rate (Autoterm Flow 5 spec-sheet figures by default) times the calibration factor. Either way it keeps the totals and a daily log itself, so nothing is lost while Home Assistant is off.

- **Fuel used (estimated)** is a total that only goes up, in litres, so Home Assistant keeps long-term statistics for it: use it in a statistics graph or a utility meter for weekly or monthly figures.
- Set **Fuel price** to what you pay per litre. The box adds up the cost as it goes, so a new price applies from then on and past costs stay as they were.
- To calibrate, fill the tank to the top, note **Fuel used**, run the heater for a few days, fill up again and divide the litres that went in by the change in **Fuel used**. Multiply **Fuel calibration factor** by that. The Tillerwell app does the sum for you.

## Run history and heater health

Hearth firmware 1.82 keeps every run (when it started and ended, its phases, fuel, cost, who started it and why it stopped) and checks the heater's health against what was normal for it when it was new: the flame at high power, how long it takes to light, the fan, and the battery while the glow plug heats.

- **Heater health** is `learning` for the first 10 runs at high, then `ok`, `watch` or `service`, with the reason as an attribute. Press **Heater serviced** after a service so it learns again.
- **Last run finished** carries the whole last run as attributes; **Last run fuel** and **Last run cost** are its fuel and cost. **Time to light**, **Battery under glow plug** and **Flame at high** are from the last run with the heater's readings, for your own graphs and automations.
- From firmware 1.84, **Heater health** also carries each part (burner, glow plug, fan, fan control, fuel pump, battery, coolant flow) as attributes, with its normal reading, what it reads now and its state. **Last service**, **Burning since service**, **Starts since service** and **Last ran** help you plan servicing; Autoterm asks for a 5 to 10 minute run every month, summer included.
- From firmware 1.85, **Service items due** counts the items due (Autoterm's intervals: 500 hours or each heating season), with each item's state, when it was last done and its interval as attributes, and `season_prompt` when the heater has just run for the first time in two months. Record services in the Tillerwell app or on the website.
- The full history, with each run's coloured timeline, is in the Tillerwell app and on the website.

## Battery use

The heater doesn't report its current either, so the box (Hearth firmware 1.62 and later) estimates what it takes from the battery the same way: time in each phase times Autoterm's power figures (about 120 W while the glow plug lights it, up to 42 W running with the pump, 30 W blowing), divided by the battery voltage the heater reports. The heater's small standby draw is left out.

- **Battery used (estimated)** is an amp-hour total that only goes up; **Battery used today** and **Battery used this run** reset at midnight and at each start. **Battery draw (estimated)** is the watts now.
- If you have a battery monitor, compare its amp-hours over a run with the estimate and set **Battery calibration factor** to measured ÷ estimated.

## Thermostat

The box runs the thermostat itself, so it keeps working if Home Assistant is off.

**Heater Care (firmware 1.47 and later).** Your range can be as narrow as 1 degree (a new box starts at 20 to 21). Every run starts at or below the bottom of the working range and goes on until the cabin reaches **high**; the heater is never stopped inside the range. Heater Care learns how fast the space heats and, if the heater would otherwise stop and start too often, lowers the bottom of the working range (never the top, and never wider than 4 degrees). On the controller's whole-degree sensor the working range is at least 2 degrees. The box keeps each run to at least 30 minutes from when the flame is established (20 for frost protection) and rests the heater 20 seconds after it has cooled down (20 minutes before firmware 1.79): heaters like this last longer with fewer, longer runs. A fault or the room reaching 5 degrees over your range always ends a run straight away.

The **Heater Care** sensors show the working range (**Heater Care start temperature**), **Minimum run left**, **Minimum rest left**, why a stop is waiting (**Heater Care holding stop**), the space's **Heating speed**, and **Early stops**: stops asked for inside a run's 30 minutes (its attribute names where the last one came from). **Room sensor stuck** and **No temperature reading** flag sensor trouble. **Reset Heater Care learning** (a disabled-by-default button) forgets what was learned.

**Centred on your set temperature (firmware 1.101 and later).** Because every run starts below the set temperature and stops at it, the room used to average a little under what you set (about a quarter of a degree in a slow cabin). Hearth now measures how far, over each heating cycle on the room sensor, and runs its working range that much higher, at most 0.5 degrees, so on average the room is at your set temperature. Your set temperature itself does not change. The diagnostic **Range lift** sensor shows the lift (0 until 3 cycles are learned, and always 0 on the controller's own sensor). Firmware 1.101 also learns warm-ups longer than 20 minutes, which a slow space has, and a **warm by** timer may start up to 6 hours early instead of 2.

**Draughts (firmware 1.102 and later).** If the room sensor falls quickly, a door or window has probably been opened, and starting the heater into a draught only wastes diesel. Hearth waits, up to a limit, for the room to recover or settle before it starts, and the **Draught detected** sensor is on for as long as the draught lasts. That wait applies only if the heater is idle (see its `hold_left_s` attribute); a run already burning carries on. The diagnostic **Start look-ahead** sensor shows how far the start point has been raised to allow for a room that keeps falling after a start.

**Heater Care is locked (firmware 1.61 and later).** Home Assistant, and anything bridged from it (HomeKit Bridge, Google Home), cannot break those two rules. Setting **Off** inside a run's 30 minutes turns the thermostat off and the box stops the run when its 30 minutes are up. A stop that cannot wait like that (the Heater switch or the **Stop** button during a preheat), or a start inside the rest after a run (20 seconds from firmware 1.79), is refused, and Home Assistant shows the box's reason, for example "Heater Care: the run has 17 more min of its minimum run to go before it can stop". Only the Tillerwell app can override, after explaining what it costs. Lowering the range from Home Assistant lets a run inside its first 30 minutes finish them first. On firmware 1.47 to 1.60 a stop from Home Assistant goes at once and is logged as an early stop.

On older firmware the thermostat behaves like the Comfort Controller set to one degree below the top of your range, and the narrowest range is the box's hysteresis setting (3 degrees unless changed).

The set points are whole degrees from 0 to 30. If the heater was started some other way (the Comfort Controller, a timer, the Heater switch), the thermostat shows **Heat** while it runs. Setting **Off** switches Auto off first and then stops the heater, because otherwise the box would start it again.

**Preheat or thermostat while it runs (Hearth firmware 1.68).** While the heater is running, the thermostat's **preset** says which kind of run it is, `preheat` (runs for its time, then stops itself) or `thermostat` (stops at the set temperature, with every Heater Care rule), and changing it switches the run without the burner stopping. Thermostat to preheat gives the heater the saved preheat duration from now (never less than what is left of its 30 minute minimum) and turns the thermostat off. Preheat to thermostat (or **Heat** during a preheat) hands the run to the thermostat. The preset is empty while the heater is not running, and switching it then is refused.

**While the heater cools down** after a thermostat run, the set temperature can be changed, and **Off** turns the thermostat off so it does not start again when the room cools. No stop is sent into the cool-down (from 1.17.0).

### Use a room sensor you already have

The box only knows the temperature at the controller. In the integration's **Configure** dialog, pick any Home Assistant temperature sensor (a Zigbee sensor in the cabin, say). It is sent to the box every 30 seconds, converted to °C, and while **Use external temperature** is on it is used for the box's thermostat and, from RoamOS 1.0036, given to the heater in place of the Comfort Controller's own reading (whole °C), so the heater's own thermostat runs on it too. **Heater temperature** shows what the heater is being told; **Controller temperature** stays the controller's own reading. If you would rather push it from an automation, use `tillerwell.set_external_temperature`; the box only trusts a value for 90 seconds. If the sensor stops reporting for an hour (a flat battery, say, while Home Assistant keeps showing its last value), the integration stops sending it and the box goes back to the controller's reading until it reports again. A sensor that keeps reporting the same temperature is still working and keeps being sent.

## Timers

The box stores up to 32 timers and fires them itself, so they run with Home Assistant and your phone off. Read them from the **Timers** sensor's `timers` attribute and replace the whole list with `tillerwell.set_timers`:

```yaml
action: tillerwell.set_timers
target:
  entity_id: climate.hearth_a1b2c3
data:
  timers:
    - mode: preheat            # or thermostat
      start: "06:30:00"
      duration_min: 60         # 20 to 480
      days: [mon, tue, wed, thu, fri]
    - mode: thermostat
      start: "18:00:00"
      duration_min: 180
      date: "2026-12-24"       # a one-off instead of days
      low_c: 19                # thermostat timers only
      high_c: 22               # to the tenth (19.2) with Hearth 1.77
      warm_by: true            # thermostat only: start early so it is 22 by 18:00 (Hearth 1.56)
```

Optional keys: `id` (a new one is made if you leave it out), `enabled` and `warm_by` (left out, a timer keeps the warm by it already had; the Timers sensor shows each timer's `warm_by`). An empty list clears all timers. The box checks every rule (30 minutes between runs, no one-off in the past, and so on) and tells you why if it refuses.

Timers only fire when the box knows the time and time zone. A boat with no internet has no network time, and the box has no battery clock, so **while the box says its clock is not set, this integration sets its time zone (if it has none) and its time from Home Assistant**. The box ignores this once it has network time.

## Other services

| Service | Use |
|---|---|
| `tillerwell.set_timers` | Replace the timer list (above) |
| `tillerwell.set_external_temperature` | Send a room temperature in °C |
| `tillerwell.set_fuel_price` | Set the diesel price per litre, optionally `from_date` (today or up to a year back): the box works out every day's cost from that date again. Needs Hearth firmware 1.63 for the date |
| `tillerwell.set_run_end` | `minutes` from now (0 to 1440): moves a running timer's end earlier or later, gives the thermostat a run time or changes it (`0` removes it), or gives a running preheat more time. Hearth firmware 1.74. Never stops a run inside Heater Care's minimum run |

## Security

The box speaks plain HTTP, and anyone on the same Wi-Fi can talk to it. That is fine on a boat's own network; do not expose the box to the internet. This integration only talks to the box, never to a cloud.

## Already using MQTT?

The firmware can also publish to Home Assistant over MQTT. You do not need both: they create separate sets of entities for the same box. Use this integration for the thermostat, services and local control, or MQTT, and switch the other off (turn MQTT off on the box's Setup tab, or remove the MQTT device).

## Troubleshooting

- **Cannot connect:** open `http://<box address>` in a browser from the same network as Home Assistant. `.local` names need mDNS between Home Assistant and the box; if that fails, use the IP address.
- **Commands do nothing or error:** the box refuses commands while **Bypass** is on or its queue is full. Turn Bypass off.
- **Temperatures unknown:** the box has not heard the heater (see the *Heater link* diagnostic) or its data is stale.
- Turn on debug logging for `custom_components.tillerwell` to see what is being sent.

## Development

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt ruff
ruff check . && ruff format --check . && pytest
```

The box's API is described in the firmware repository. The tests run the integration against a mocked box using Home Assistant's own test harness.

## Licence

MIT, see [LICENSE](LICENSE).
