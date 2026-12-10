"""Constants for the Voltello (VE-X) integration."""

from __future__ import annotations

DOMAIN = "voltello_vex"
DEFAULT_NAME = "Voltello"
DEFAULT_BASE_URL = "https://acapi.vecddevau1.village.energy/xv1"

CONF_API_KEY = "api_key"
CONF_CUSTOMER_ID = "customer_id"
CONF_BASE_URL = "base_url"
CONF_SERVICE_POINT_ID = "service_point_id"
CONF_INVERTER_ID = "inverter_endpoint_id"
CONF_BATTERY_ID = "battery_endpoint_id"
CONF_METER_ID = "meter_endpoint_id"
CONF_FEED_IN_ENTITY = "feed_in_price_entity"
CONF_PV_ENTITY = "pv_power_entity"
CONF_CURTAILMENT_CONTRACT = "curtailment_contract_id"
STORAGE_VERSION = 1

# How often VE-X is called. Village Energy asked API users to keep their calls down
# (support ticket #6097), so these are constants rather than options. Calling more often
# than once per Voltello cycle would gain nothing, because the control log cannot change
# faster than that.
CYCLE_S = 300               # Voltello re-issues its commands every 5 minutes.
QUIET_S = 900               # While feed-in is clearly positive there is nothing to curtail.
QUIET_FEED_IN_ABOVE = 0.02  # "Clearly positive": above 2 c/kWh ($/kWh, as Amber reports it).
DAYLIGHT_PV_W = 50          # Solar output above this counts as daylight.
FAILURES_BEFORE_BACKOFF = 3  # Failed calls in a row before polling backs off.
# While VE-X keeps failing, the wait doubles from 10 minutes (10, 20, 40) up to this cap, so a
# short outage is noticed within minutes and a long one costs one call an hour. A flat hourly
# pause made three outages in December 2026 look 56 minutes long when VE-X was back sooner.
MAX_BACKOFF_S = 3600
# VE-X has refused good keys before (a header bug that Village Energy has since fixed), so
# Home Assistant asks for a new key only after this many refusals in a row.
REFUSALS_BEFORE_REAUTH = 3
STALE_S = 1200              # Entities become unavailable 20 minutes after the last good read.
TICK_S = 60                 # The coordinator wakes every minute but calls VE-X only when due.
# How long one call may take before it counts as failed. VE-X sometimes takes many seconds to
# build its answer: on 2026-12-06 three calls in a row took longer than the earlier limit of 20
# seconds, and a call a little later took 5.9 seconds. 40 seconds still leaves room within the
# one-minute tick.
REQUEST_TIMEOUT_S = 40
