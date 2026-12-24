"""The polling rule: decides when the next call to VE-X is due.

This module has no Home Assistant imports, so the rule can be tested on its own.

- Calls are made only in daylight: when the sun is above the horizon, or when the optional
  PV sensor reads more than DAYLIGHT_PV_W.
- In daylight, one call every CYCLE_S seconds, or every QUIET_S seconds while the feed-in
  price is above QUIET_FEED_IN_ABOVE (there is nothing to curtail then). After a failed call
  the longer wait does not apply until a call succeeds, so that one failure does not leave
  the last reading to go stale.
- After FAILURES_BEFORE_BACKOFF failed calls in a row, the wait doubles from twice the
  cycle (10, 20, 40 minutes) up to MAX_BACKOFF_S, until a call succeeds.

So there are never more than twelve calls an hour, and none overnight, except the very first
call after the integration is added.
"""

from __future__ import annotations

from dataclasses import dataclass

from .const import CYCLE_S, DAYLIGHT_PV_W, FAILURES_BEFORE_BACKOFF, MAX_BACKOFF_S, QUIET_FEED_IN_ABOVE, QUIET_S


@dataclass(frozen=True)
class PollState:
    """What the rule needs to remember between calls. It is saved, so it survives restarts."""

    last_call: float | None = None      # epoch seconds of the last call, good or bad
    last_success: float | None = None   # epoch seconds of the last good read
    failures: int = 0                   # consecutive failed calls


def is_daylight(sun_state: str | None, pv_w: float | None) -> bool:
    """True when the sun is above the horizon, or the PV sensor reads more than DAYLIGHT_PV_W."""
    if sun_state == "above_horizon":
        return True
    if pv_w is not None and pv_w > DAYLIGHT_PV_W:
        return True
    return False


def interval_s(state: PollState, feed_in: float | None) -> int:
    """The seconds to wait between daylight calls, given recent failures and the feed-in price."""
    quiet = state.failures == 0 and feed_in is not None and feed_in > QUIET_FEED_IN_ABOVE
    normal = QUIET_S if quiet else CYCLE_S
    if state.failures < FAILURES_BEFORE_BACKOFF:
        return normal
    doublings = min(state.failures - FAILURES_BEFORE_BACKOFF + 1, 8)  # bounded: no huge powers
    return max(normal, min(CYCLE_S * 2 ** doublings, MAX_BACKOFF_S))


def due(state: PollState, now: float, daylight: bool, feed_in: float | None) -> bool:
    """Whether a call should be made now."""
    if state.last_call is None:
        # The very first call is made at any hour, so a new installation shows its state at once.
        return True
    if not daylight:
        return False
    return now - state.last_call >= interval_s(state, feed_in)


def after_call(state: PollState, now: float, ok: bool) -> PollState:
    """The state to remember after a call: a success clears the failure count."""
    if ok:
        return PollState(last_call=now, last_success=now, failures=0)
    return PollState(last_call=now, last_success=state.last_success, failures=state.failures + 1)
