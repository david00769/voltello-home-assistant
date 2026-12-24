# Changelog

## 0.1.4 (unreleased)

- A command stamped more than five minutes in the future is no longer treated as in force.
- **An old command is no longer shown as in force.** If VE-X answered with a command more
  than 20 minutes old, export control and curtailment stayed on, and the blueprint kept its
  loads running. Such a command, or one with no issue time, now reads off or unknown. The age
  is checked at each call, so after a failed call an old command can still be shown for up to
  about 20 more minutes.
- **One failed call no longer blanks the device while the feed-in price is positive.** The
  retry waited 15 minutes, past the 20 minutes the last reading lasts. It now comes after 5.
- **Declares that it needs the `sun` integration.** On a Home Assistant set up without it,
  VE-X was called once and then never again, with nothing said.

## 0.1.3 (2026-12-11)

- **A VE-X outage is noticed ending within minutes, not an hour.** After three failed calls
  in a row the integration used to call only once an hour, so an outage of a few minutes left
  the entities unavailable for about an hour: three outages between 3 and 11 December 2026,
  answered with HTTP 504 by VE-X, each lasted 56 minutes here. The wait now grows to 10, 20
  and 40 minutes, then hourly. It is never shorter than the normal wait, so there are still
  never more than twelve calls an hour.

## 0.1.2 (2026-12-06)

- **A slow answer from VE-X is no longer a failure.** A call may now take up to 40 seconds,
  instead of 20, before it counts as failed. On 2026-12-06 VE-X was slow enough that three
  calls in a row passed 20 seconds, which paused polling for an hour and made the entities
  unavailable, although VE-X was answering a few minutes later.

- **New blueprint, "Use curtailed solar".** It turns the loads you choose on while Voltello
  curtails your solar and the battery is nearly full (98% by default), and off again ten
  minutes after curtailment ends or when the battery falls below 95%. It never starts on a
  stale Voltello feed. The tests run it as a real automation.
- **Documentation rewritten in plain English.** The README is now a complete guide:
  requirements, installation, setup, a table of every entity, how to read Voltello's
  commands, the blueprint, a note for BLUETTI owners on export headroom, the polling rule,
  privacy, troubleshooting, and how the code is organised. The setup and options screens
  explain each field more fully, and every module and function in the code has a docstring.
  No behaviour has changed.

## 0.1.1 (2026-11-23)

- A refused key (401/403) asks for a new one only after 3 refusals in a row; until then it
  is an ordinary failed call (backoff, last reading kept, one warning). VE-X has refused
  good keys before, and one bad answer should not stop the integration.
- The base URL must be https (the API key is sent with every request); plain http is
  accepted only for a test server on this machine.
- Failure reasons are logged once (warning) and the recovery once (info).

## 0.1.0 (2026-11-23)

First release.

- Config flow: API key and customer id; the service point and the inverter, battery and
  meter endpoints are discovered.
- Export control, curtailment (by your solar plan's contract), inverter and battery
  commands, the raw control log, staleness and failure count.
- Polling fixed in code: every 5 minutes in daylight, 15 minutes while feed-in is above
  2 c, hourly after 3 failures, none overnight except a new install's first read. The last
  call is stored, so restarts add no call; the last reading is shown again after a restart.
- Diagnostics with every id, the key, the NMI and the address redacted.
