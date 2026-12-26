"""AI Build Advisor policy. Not an HTTP endpoint; use only with trusted server records."""
import os
import re
from dataclasses import dataclass

CURRENCY = "aud"
SINGLE_BUILD_CENTS = 110
BUILD_MODES = frozenset({"safe_power", "maximum_power", "street", "track", "best_value"})
STATES = frozenset({"ACT","NSW","NT","QLD","SA","TAS","VIC","WA"})
AI_GUIDANCE_NOTICE = (
    "AI-generated build guidance. Recommendations are not independently verified fitment. "
    "Confirm fitment and local road legality with your workshop or parts supplier before ordering."
)
GUIDANCE_FIELDS = ("make", "model", "year", "variant", "body-style")


def ai_guidance_mode():
    return os.getenv("BUILD_AI_GUIDANCE_MODE") == "true"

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

def motorweb_guidance_identity(record):
    """Accept a MotorWeb vehicle that returned the public identity fields."""
    if not isinstance(record, dict):
        raise PermissionError()
    values = {key: str(record.get(key) or "").strip() for key in GUIDANCE_FIELDS}
    if not all(values.values()) or not re.fullmatch(r"[0-9]{4}", values["year"]):
        raise PermissionError()
    if values["variant"].upper() in ("UNKNOWN", "TBC", "N/A"):
        raise PermissionError()
    identity = dict(make=values["make"], model=values["model"], year=int(values["year"]),
                    body=values["body-style"], variant=values["variant"])
    engine = str(record.get("engine-code") or record.get("engine") or "").strip()
    if engine:
        identity["engine"] = engine
    transmission = str(record.get("transmission-code") or "").strip()
    if transmission:
        identity["transmission"] = transmission
    drivetrain = str(record.get("drivetrain") or "").strip()
    if drivetrain:
        identity["drivetrain"] = drivetrain
    return identity


def build_request(mode, vehicle, identity, budget_cents, guidance=False):
    """Validate before checkout or generation. Identity must be server-verified."""
    if mode not in BUILD_MODES:
        raise ValueError("Unknown build mode")
    if not isinstance(budget_cents, int) or isinstance(budget_cents, bool) or budget_cents <= 0:
        raise ValueError("Positive budget required")
    required = ("make", "model", "year", "body") if guidance else ("make", "model", "year", "engine", "body")
    if not all(str(identity.get(k) or "").strip() for k in required):
        raise ValueError("Exact vehicle identity required")
    if not re.fullmatch(r"[0-9]{4}", str(identity["year"])):
        raise ValueError("Exact model year required")
    return {"mode": mode, "vehicle": vehicle, "budget_cents": budget_cents,
            "currency": CURRENCY, "identity": dict(identity)}
