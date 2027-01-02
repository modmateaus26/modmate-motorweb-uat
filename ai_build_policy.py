"""AI Build Advisor policy. Not an HTTP endpoint; use only with trusted server records."""
import re
from dataclasses import dataclass

CURRENCY = "aud"
SINGLE_BUILD_CENTS = 110
MONTHLY_BUILD_CENTS = 500
BUILD_MODES = frozenset({"safe_power", "maximum_power", "street", "track", "best_value"})
STATES = frozenset({"ACT","NSW","NT","QLD","SA","TAS","VIC","WA"})

@dataclass(frozen=True)
class VehicleKey:
    state: str
    plate: str
    vin: str = ""

def vehicle_key(state, plate, vin=""):
    state = str(state or "").strip().upper()
    plate = re.sub(r"[\s-]+", "", str(plate or "").upper())
    vin = str(vin or "").strip().upper()
    if state not in STATES or not re.fullmatch(r"[A-Z0-9]{1,10}", plate):
        raise ValueError("Valid Australian registration and state required")
    if vin and not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin):
        raise ValueError("Invalid VIN")
    return VehicleKey(state, plate, vin)

def same_vehicle(bound, requested):
    return (bound.state == requested.state and bound.plate == requested.plate
            and (not bound.vin or bound.vin == requested.vin))

@dataclass(frozen=True)
class Subscription:
    account_id: str
    vehicle: VehicleKey
    paid_until: int
    status: str

def subscription_allows(subscription, account_id, vehicle, now):
    """Inputs must come from authenticated account and verified billing/lookup."""
    return bool(account_id and subscription.account_id == account_id
                and subscription.status in {"active", "cancel_at_period_end"}
                and subscription.paid_until > now
                and same_vehicle(subscription.vehicle, vehicle))

def build_request(mode, vehicle, identity, budget_cents):
    """Validate before checkout or generation. Identity must be server-verified."""
    if mode not in BUILD_MODES:
        raise ValueError("Unknown build mode")
    if not isinstance(budget_cents, int) or isinstance(budget_cents, bool) or budget_cents <= 0:
        raise ValueError("Positive budget required")
    if not all(str(identity.get(k) or "").strip() for k in
               ("make", "model", "year", "engine", "body")):
        raise ValueError("Exact vehicle identity required")
    if not re.fullmatch(r"[0-9]{4}", str(identity["year"])):
        raise ValueError("Exact model year required")
    return {"mode": mode, "vehicle": vehicle, "budget_cents": budget_cents,
            "currency": CURRENCY, "identity": dict(identity)}
