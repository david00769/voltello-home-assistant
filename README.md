# Voltello (VE-X, unofficial) for Home Assistant

This is a Home Assistant integration that shows you what your Voltello plans are doing to
your battery and solar inverter. It reads Village Energy's VE-X customer API and turns the
answer into ordinary Home Assistant entities: whether solar export is being limited, and to
what; which mode the battery has been put in; and the raw list of commands Voltello has
sent.

It is **read-only**: it never sends anything to Voltello, your battery or your inverter. It
is **unofficial**: it is not made, supported or endorsed by Village Energy.

[![Open your Home Assistant instance and open this repository inside HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=david00769&repository=voltello-home-assistant&category=integration)

## Contents

- [Why you might want it](#why-you-might-want-it)
- [What you need](#what-you-need)
- [Installation](#installation)
- [Setting it up](#setting-it-up)
- [The entities](#the-entities)
- [Reading Voltello's commands](#reading-voltellos-commands)
- [Using curtailed solar: the blueprint](#using-curtailed-solar-the-blueprint)
- [BLUETTI owners: give the battery some export headroom](#bluetti-owners-give-the-battery-some-export-headroom)
- [How often it asks VE-X](#how-often-it-asks-ve-x)
- [Privacy](#privacy)
- [Troubleshooting](#troubleshooting)
- [Development and tests](#development-and-tests)
- [License](#license)

## Why you might want it

Voltello manages a home battery and solar system through "plans". A plan might charge the
battery from the grid when the wholesale price is low, or stop the house exporting solar
when exporting would cost money, for example when the feed-in price is negative. The
Voltello app shows what it decided, but Home Assistant cannot see any of it, so your own
automations cannot react to it.

With this integration, Home Assistant knows, every five minutes during daylight:

- **When your solar is being held back.** While an export limit is in force, the panels
  produce less than they could. That is free energy you could use instead: run the air
  conditioning, heat water, run the pool pump or charge a car. The
  [blueprint](#using-curtailed-solar-the-blueprint) in this repository does exactly that.
- **What the battery has been told to do**: self-consume, stay idle, charge or discharge,
  and at what power. A dashboard can show it, and your own battery logic can be checked
  against it.
- **What happened over time.** The entities are recorded like any others, so you can see
  how often your solar was curtailed and how your plans behaved.

It was written for one household on Amber Electric with a BLUETTI EP2000 battery, which uses
it to soak up curtailed solar with air conditioning and to decide when topping the battery
up from the grid pays. Nothing in it is specific to that house, and it should work for any
Voltello customer who has VE-X API access.

## What you need

- A solar and battery system managed by Voltello through the Voltello app.
- A VE-X **API key**. Create one in the Voltello app under Menu, Manage Access, API Access.
- Your Voltello **customer id**. The app does not show it, so ask Village Energy support.
- Home Assistant 2026.10 or later.

## Installation

Install it with HACS (recommended) or by hand. Either way, restart Home Assistant
afterwards.

**With HACS.** Use the button above, or in HACS open the three-dot menu, choose Custom
repositories, add `https://github.com/david00769/voltello-home-assistant` with the type
Integration, and then download "Voltello (VE-X, unofficial)". The integration is not in the
HACS default list because HACS does not recognise its license (see [License](#license)), so
it has to be added as a custom repository.

**By hand.** Copy the folder `custom_components/voltello_vex/` from this repository into the
`custom_components` folder of your Home Assistant configuration directory.

## Setting it up

1. In Home Assistant, go to Settings, Devices & services, Add integration, and choose
   "Voltello (VE-X, unofficial)".
2. Enter your API key and customer id. Leave the API base URL as it is unless Village Energy
   has given you a different one.
3. The integration finds everything else itself: your service point (your site; if you have
   more than one, you are asked to choose) and the site's inverter, battery and meter.

Three optional settings are available under the integration's Configure button:

- **Solar plan contract.** If more than one of your plans can limit export, choose the one
  that curtails solar, for example "Solar for Amber". The list shows the contracts seen in
  the control log so far. The customer API does not say what each contract is for, so the
  integration cannot work this out by itself. If you leave it empty, any export limit counts
  as curtailment, which is right for most households.
- **Feed-in price sensor**, in $/kWh. While the feed-in price is clearly positive (above
  2 c/kWh) there is nothing to curtail, so the integration then asks VE-X every 15 minutes
  instead of every 5.
- **PV power sensor**, in W. The integration only asks VE-X during daylight, which it judges
  from the sun. If you choose a PV sensor, any time it reads above 50 W also counts as
  daylight. This helps if your sun entity is ever unavailable.

## The entities

Each service point becomes one device, called Voltello, with these entities.

| Entity | What it tells you |
| --- | --- |
| `binary_sensor.voltello_export_control_active` | On while Voltello is limiting export, whichever plan set the limit. |
| `binary_sensor.voltello_curtailment_active` | On while your solar plan has set an export limit, so the panels are being held back. Its attributes give the contract that set the limit and the allowed export. This is the entity to use in automations. |
| `sensor.voltello_allowed_export` | The export allowed under the current limit, in kW (often 0.05). Unknown when no limit applies. |
| `sensor.voltello_inverter_current_power` | The inverter's output at the moment the current command was issued, in kW. VE-X counts generation as negative. |
| `sensor.voltello_inverter_power_setpoint` | The inverter power set-point in the current command, in kW. |
| `sensor.voltello_battery_mode` | What the battery has been told to do, using VE-X's names, for example `scm` (self-consume) or `idle`. |
| `sensor.voltello_battery_power_setpoint` | The battery power set-point in the current command, in kW. |
| `sensor.voltello_battery_soc_discharge_threshold` | The state of charge below which the battery may not discharge, in %. |
| `sensor.voltello_vex_detail` (diagnostic) | The time the current inverter command was issued. Its `endPoints` attribute holds the raw control log exactly as VE-X sent it. |
| `binary_sensor.voltello_vex_stale` (diagnostic) | On during daylight when the last good answer from VE-X is more than 20 minutes old. It is off at night, when no calls are made. |
| `sensor.voltello_vex_failures` (diagnostic) | How many calls to VE-X have failed in a row. |

Twenty minutes after the last good answer, every entity except the last two becomes
unavailable. That happens every night, because no calls are made overnight, and during any
longer VE-X outage. A value that might be out of date is shown as unavailable rather than
left looking current.

## Reading Voltello's commands

Voltello sends its commands again every five minutes, and the integration shows the ones
currently in force. A command issued more than 20 minutes before the answer that carries it
(or with no issue time) is not treated as in force: the binary sensors read off and the command
values unknown, while `sensor.voltello_vex_detail` still shows when it was issued. The same
applies to an issue time more than five minutes in the future; less than that is taken as the
two clocks disagreeing. The age is checked when VE-X is called, not in between. While feed-in
is clearly positive VE-X is asked every 15 minutes, so a command on screen can then have been
issued about 35 minutes ago, and after failed calls about 40.

Two kinds of inverter command look alike in the control log but mean
very different things:

- **"DER set from X kW to max output"** is a routine command that Voltello repeats all day
  when nothing is limited. X is simply the inverter's output at that moment. It is not a
  limit.
- **"DER export limit set from X kW to 0.05 kW"** (or whatever your plan allows) is a real
  export limit. It carries `enableExportControl` set to true and a numeric
  `exportPSetPoint`. This is what `curtailment_active` follows, using the rule Village Energy
  gave: export control is on when `enableExportControl` is true and `exportPSetPoint` is a
  number, and that number is the allowed export in kW.

## Using curtailed solar: the blueprint

[![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fdavid00769%2Fvoltello-home-assistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdavid00769%2Fuse_curtailed_solar.yaml)

The automation blueprint `blueprints/automation/david00769/use_curtailed_solar.yaml` turns
the loads you choose on while Voltello is holding your solar back, and off again once it
stops.

- **It starts the loads** when curtailment is active, the Voltello feed is not stale, and the
  battery is at or above a start level (98% by default).
- **It stops them** ten minutes after curtailment ends (or after the Voltello entities become
  unavailable), or when the battery has been below a stop level (95% by default) for two
  minutes. The ten-minute wait rides out brief gaps between Voltello's commands.

**Why it waits for a nearly full battery rather than a full one.** While export is limited,
a battery that still has room takes the spare solar itself, so an extra load only helps once
the battery is nearly full. Under Voltello's control a battery may also never read exactly
100%: a BLUETTI EP2000 tops out at 98 or 99%. A rule that waited for 100% never ran on a
sunny afternoon when about 1.5 to 1.9 kWh of solar was thrown away.

**Choose its loads with care.** When it stops, it turns its loads off whether or not it was
the one that turned them on. Point it at loads that should only ever run on spare solar, such
as a pool pump or a hot-water boost switch, or at a script that starts an air conditioner and
later puts it back the way it was. Do not point it at something people also switch on by
hand.

## BLUETTI owners: give the battery some export headroom

On a BLUETTI EP2000 with an EBOX, Voltello's gateway applies the export limit locally, over
Modbus: it keeps adjusting register 57511 (the inverter's output limit) to the house's load
plus the allowed export. How much export is allowed turned out to matter a great deal:

- **With Voltello's minimum export of 0.05 kW** (the Solar for Amber setting), the EBOX held
  the solar output down to the house's load instead of charging a battery that still had
  room. On one afternoon about 6.5 kW of solar was available, and the battery, at 67%, barely
  charged.
- **With the minimum export raised to 0.3 kW**, under the same kind of limit, the battery took
  more than 90% of the spare solar and filled up.

If your battery does not charge from solar while export is limited, raise the minimum export
in the Voltello app's Solar for Amber settings. The cost is small: exporting 0.3 kW at a
feed-in price of -2 c/kWh costs about 0.6 c an hour. BLUETTI and Village Energy have been
asked what the correct value is, and this section will be updated when they answer.

## How often it asks VE-X

The polling rule is fixed in the code, at the level Village Energy asked API users to keep
to, and cannot be changed in the settings.

- One call every five minutes during daylight, which matches how often Voltello re-issues its
  commands. No calls overnight, except the very first call after you add the integration, so
  that a new installation shows its state straight away.
- One call every 15 minutes while the feed-in price is above 2 c/kWh, if you have chosen a
  feed-in price sensor.
- After three failed calls in a row, the wait grows to 10, 20 and 40 minutes, then one call
  an hour, until a call succeeds.
- After a failed call the 15-minute wait for a positive feed-in price is not used until a call
  succeeds, so that one failure does not make the entities unavailable.
- If VE-X refuses the API key (HTTP 401 or 403) three times in a row, Home Assistant asks you
  for a new key. One refusal is not enough, because VE-X has refused good keys before. Three
  refusals take about ten minutes in daylight, or until the next morning at night.
- A call that takes longer than 40 seconds counts as failed. VE-X can take several seconds
  to build its answer.
- An answer without a control log counts as a failed call, and the last good state is kept.
- The time of the last call is saved, so restarting Home Assistant, reloading the integration
  or changing its options never adds an extra call.
- In all cases, no more than twelve calls an hour.

## Privacy

The integration only reads. Each call sends your API key, in a request header, to the VE-X
address you configured, and the integration only accepts an https address for that. Nothing
is sent anywhere else.

The "Download diagnostics" file is meant to be safe to attach to a bug report. It contains the
polling state and the last control log, with your API key, customer id, service point,
endpoint and contract ids, national metering identifier (NMI) and address removed.

## Troubleshooting

**Everything is unavailable in the evening.** That is expected. The integration makes no
calls overnight, and its entities become unavailable 20 minutes after the last good answer.
They come back with the first call after sunrise.

**"VE-X refused the key or customer id".** Check both values. If they are right, Village
Energy may need to enable API read access on your account.

**"VE-X answered without a control log for this site".** The key was accepted but could not
read the commands for your site. This also usually means Village Energy needs to enable API
read access.

**Curtailment shows as on although your solar is not being limited.** Another plan, a battery
plan for example, may be setting export limits. Choose your solar plan's contract in the
integration's options, as described in [Setting it up](#setting-it-up).

**`vex_failures` keeps rising.** VE-X is not answering. The integration logs the reason once,
as a warning, and then calls less often (10, 20, 40 minutes, then hourly) until VE-X answers
again.

## Development and tests

The tests use Home Assistant's own test harness, pinned to one Home Assistant release so that
results are reproducible: Python 3.14 with `pytest-homeassistant-custom-component` 0.13.375,
which corresponds to Home Assistant 2026.10.4 (see `requirements_test.txt`).

    python -m pip install -r requirements_test.txt
    python -m pytest -q

They cover the polling rule, how the control log is read, discovery of the site's equipment,
the configuration screens (setup, re-authentication and options), the entities and their
ids, staleness, restarts, the redaction of the diagnostics file, and the blueprint, which
they run as a real automation. Every VE-X answer in the tests is hand-written with made-up
ids, and no test calls VE-X. GitHub Actions also runs Home Assistant's `hassfest` check and
the HACS check on every push.

The code keeps the parts that make decisions separate from Home Assistant, so that they can
be tested on their own:

| File | Purpose |
| --- | --- |
| `api.py` | The VE-X client: three read-only calls. |
| `policy.py` | The polling rule: whether a call is due. |
| `discovery.py` | Finds the site's service points and its inverter, battery and meter. |
| `control_log.py` | Reads VE-X's control log and works out the values the entities show. |
| `coordinator.py` | Wakes every minute, calls VE-X when the polling rule says so, and keeps the result. |
| `config_flow.py` | The setup, re-authentication and options screens. |
| `entity.py`, `binary_sensor.py`, `sensor.py` | The entities. |
| `diagnostics.py` | The redacted diagnostics download. |

## License

PolyForm Noncommercial 1.0.0 (see `LICENSE`). It is free for personal and other noncommercial
use. For a commercial license, contact [david00769](https://github.com/david00769) by opening an issue in this repository. Because HACS does not
recognise this license, install the integration as a HACS custom repository; it is not in the
HACS default list.
