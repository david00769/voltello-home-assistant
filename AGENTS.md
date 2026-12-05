# Voltello (VE-X, unofficial): agent rules

A read-only Home Assistant integration that shows what Voltello plans are doing to a
battery and solar inverter, from Village Energy's VE-X customer API.

## Working on this repository

- The maintainer commits directly to `main`; outside contributions come as pull requests.
- Keep the repository publishable: no secrets, real addresses, exported Home Assistant
  storage, personal data, or paths from anyone's machine.
- If this checkout sits inside a private workspace, that workspace's own agent rules apply
  as well: look for an `AGENTS.md` in the directories above this repository.

## This project

- Read-only: the integration never sends commands to VE-X, the inverter or the battery.
- Tests: `python -m pip install -r requirements_test.txt`, then `python -m pytest -q`.
  They are pinned to one Home Assistant release (`requirements_test.txt`). Test VE-X
  answers are hand-written with made-up ids; no test may call VE-X.
- Keep decision logic separate from Home Assistant so it stays testable on its own.
- Licensed PolyForm Noncommercial; see `LICENSE`.
