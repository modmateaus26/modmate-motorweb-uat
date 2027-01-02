#!/usr/bin/env python3
"""Deterministic ShopTheBuild catalogue generator.

Writes the small hand-seeded categories and about 5,000 Performance
parts, split by subcategory, under frontend/catalog/. Re-running this
script overwrites those generated files with the same bytes.

  python3 scripts/generate_catalog.py
  python3 scripts/generate_catalog.py --apply path/to/catalog.json

--apply splits a combined catalogue (the admin download) back into the
same files without inventing new parts. It is how an assistant publishes
Shannon's edits. It does not touch the backend.

  python3 scripts/generate_catalog.py --vehicles-only

--vehicles-only rewrites the example Japanese and Ford catalogues and
their planner generation rows. It does not touch the checked Commodore
file or the Performance examples.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from vehicle_families import attach_example_catalogues, print_vehicle_report, write_vehicle_examples

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "frontend" / "catalog"
PLACEHOLDERS = CATALOG / "placeholders"

PRICING_NOTE = (
    "Example pricing. These figures are placeholders until they are updated. Not a quote."
)

# Exact Performance targets. Bigger mechanical areas are weighted higher.
# Sum is 5,000. Only "Motorbike performance" is section motorbike.
PERFORMANCE_TARGETS = [
    ("Engine internals", "car", 480),
    ("Forced induction", "car", 460),
    ("Intake", "car", 260),
    ("Exhaust", "car", 440),
    ("Fuel system", "car", 300),
    ("Ignition", "car", 200),
    ("Engine management and tuning", "car", 260),
    ("Cooling", "car", 220),
    ("Drivetrain and clutch", "car", 280),
    ("Suspension", "car", 400),
    ("Brakes", "car", 380),
    ("Wheels and tyres", "car", 260),
    ("Chassis and bracing", "car", 200),
    ("Aero", "car", 150),
    ("Nitrous", "car", 130),
    ("Gauges and electronics", "car", 180),
    ("Motorbike performance", "motorbike", 400),
]

ACCENTS = ["#8FBF00", "#FF5A1F", "#2B2D31", "#17334b", "#5c6b73"]


def slug(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in {" ", "-", "/"}:
            out.append("-")
    collapsed = "".join(out)
    while "--" in collapsed:
        collapsed = collapsed.replace("--", "-")
    return collapsed.strip("-")


def lines(block: str) -> list[str]:
    return [line.strip() for line in block.strip().splitlines() if line.strip()]


def price_for(low: int, high: int, index: int) -> int:
    span = max(high - low, 0)
    bucket = index % 9
    value = low + span * (bucket / 8)
    value += ((index // 9) % 5) * (span / 40 if span else 0)
    rounded = int(round(value / 10.0) * 10)
    return max(low, min(high, rounded))


def expand(components: list[tuple[str, int, int]], variants: list[str], finishes: list[str]) -> list[tuple[str, str, str, int, int]]:
    pool = []
    for label, low, high in components:
        for variant in variants:
            for finish in finishes:
                pool.append((label, variant, finish, low, high))
    return pool


def grow_pool(pool: list[tuple[str, str, str, int, int]], target: int) -> list[tuple[str, str, str, int, int]]:
    """Top up a short grid with a fixed size word. The base grid is preferred."""
    if len(pool) >= target:
        return pool
    specs = ["standard duty", "heavy duty", "narrow fit", "wide fit", "short length", "long length"]
    grown = list(pool)
    cursor = 0
    while len(grown) < target:
        label, variant, finish, low, high = pool[cursor % len(pool)]
        spec = specs[(cursor // len(pool)) % len(specs)]
        grown.append((label, f"{variant}, {spec}", finish, low, high))
        cursor += 1
        if cursor > target * 8:
            raise SystemExit(f"Could not grow pool to {target}")
    return grown


def performance_parts(sub_name: str, section: str, target: int, pool: list[tuple[str, str, str, int, int]]) -> list[dict]:
    pool = grow_pool(pool, target)
    sub_slug = slug(sub_name)
    photo = f"catalog/placeholders/{sub_slug}.svg"
    parts = []
    seen = set()
    for index, (label, variant, finish, low, high) in enumerate(pool[:target]):
        name = f"{label}, {variant}, {finish}"
        if name in seen:
            raise SystemExit(f"Duplicate name in {sub_name}: {name}")
        seen.add(name)
        parts.append({
            "id": f"perf-{sub_slug}-{index + 1:04d}",
            "name": name,
            "category": "Performance",
            "subcategory": sub_name,
            "price": price_for(low, high, index),
            "description": (
                f"Example {sub_name.lower()} part: {label.lower()} in a {variant} "
                f"specification with a {finish} finish. Placeholder price, not a quote."
            ),
            "photo": photo,
            "section": section,
            "example": True,
            "generated": True,
            "pricingStatus": "placeholder",
            "affiliateUrl": "",
        })
    return parts


def performance_pools() -> dict[str, list[tuple[str, str, str, int, int]]]:
    street_track = lines("""
        street
        track day
        endurance
        drag strip
        circuit
        high-rpm
        torque
        response
    """)
    finishes = lines("""
        natural
        black finish
        polished
        coated
        ceramic coated
    """)
    return {
        "Engine internals": expand(
            [
                ("Forged piston set", 900, 2800),
                ("Connecting rod set", 700, 2400),
                ("Crankshaft", 1600, 4200),
                ("Main bearing set", 120, 480),
                ("Rod bearing set", 100, 420),
                ("Head stud kit", 220, 780),
                ("Performance camshaft", 380, 1600),
                ("Valve spring set", 180, 720),
                ("Valve retainer set", 120, 460),
                ("Pushrod set", 140, 520),
                ("Rocker arm set", 260, 980),
                ("Timing chain set", 180, 740),
                ("Oil pump", 160, 680),
                ("Piston ring set", 120, 420),
                ("Intake valve set", 200, 860),
                ("Exhaust valve set", 200, 900),
            ],
            ["standard bore", "+0.020 over", "+0.040 over", "+0.060 over", "stroker", "lightweight", "street compression", "high compression"],
            ["standard", "coated", "cryo treated", "bushed"],
        ),
        "Forced induction": expand(
            [
                ("Single turbocharger", 1200, 4200),
                ("Twin turbocharger set", 2800, 9800),
                ("Supercharger kit", 4500, 9800),
                ("External wastegate", 280, 920),
                ("Blow-off valve", 160, 520),
                ("Front-mount intercooler", 420, 1600),
                ("Charge pipe set", 260, 880),
                ("Boost controller", 180, 740),
                ("Turbo manifold", 480, 1800),
                ("Compressor inlet", 140, 460),
                ("Recirculation valve", 160, 540),
                ("Turbo blanket", 80, 280),
            ],
            ["small frame", "medium frame", "large frame", "street boost", "track boost", "low mount", "top mount", "high mount"],
            finishes,
        ),
        "Intake": expand(
            [
                ("Cold air intake kit", 180, 720),
                ("Short ram intake", 140, 520),
                ("Panel filter", 40, 160),
                ("Intake manifold", 480, 1800),
                ("Throttle body", 180, 740),
                ("Velocity stack set", 80, 320),
                ("Airbox lid", 60, 240),
                ("Intake hose", 40, 180),
            ],
            ["single inlet", "dual inlet", "high-flow", "heat shielded", "larger bore", "oem replacement", "sealed box", "open element", "ram air"],
            ["natural", "black finish", "carbon look", "polished"],
        ),
        "Exhaust": expand(
            [
                ("Cat-back exhaust system", 700, 2800),
                ("Axle-back exhaust", 420, 1600),
                ("Header set", 600, 2400),
                ("Front pipe", 220, 860),
                ("Mid pipe", 180, 740),
                ("Tailpipe section", 120, 480),
                ("Exhaust tip set", 60, 280),
                ("Exhaust manifold", 380, 1400),
                ("Flex section", 50, 220),
            ],
            ["2.25 inch", "2.5 inch", "3 inch", "3.5 inch", "dual outlet", "single outlet", "mandrel bent", "x-pipe", "h-pipe", "merge collector"],
            ["stainless", "black finish", "polished", "ceramic coated", "titanium look"],
        ),
        "Fuel system": expand(
            [
                ("Dual-feed 4-barrel carburettor", 480, 1400),
                ("Vacuum-secondary carburettor", 360, 1100),
                ("EFI throttle body", 420, 1600),
                ("Electric fuel pump", 120, 680),
                ("Fuel pressure regulator", 80, 360),
                ("High-flow injector set", 280, 1200),
                ("Fuel rail", 140, 520),
                ("Fuel filter", 30, 140),
                ("Braided fuel hose kit", 70, 320),
                ("Surge tank", 180, 640),
            ],
            ["450 CFM style", "600 CFM style", "750 CFM style", "850 CFM style", "return style", "in-tank", "mechanical", "external"],
            ["natural", "black finish", "polished", "gold finish"],
        ),
        "Ignition": expand(
            [
                ("Ignition coil", 40, 280),
                ("Spark plug set", 20, 160),
                ("Ignition lead set", 40, 260),
                ("Distributor", 180, 720),
                ("Ignition module", 80, 420),
                ("Coil-on-plug set", 160, 680),
            ],
            ["street heat range", "cold heat range", "high output", "rev limit raised", "wasted spark", "coil near plug", "race gap", "resistor"],
            ["standard", "black finish", "epoxy filled", "screened", "braided"],
        ),
        "Engine management and tuning": expand(
            [
                ("Performance ECU tune package", 450, 1800),
                ("Plug-in ECU", 900, 2800),
                ("Wideband controller", 180, 620),
                ("MAP sensor", 60, 280),
                ("Boost solenoid kit", 80, 320),
                ("Throttle pedal controller", 120, 420),
                ("Knock monitor", 160, 540),
                ("Data logger", 220, 980),
            ],
            ["naturally aspirated", "turbo", "flex fuel", "track map", "economy map", "tow map", "pump fuel", "e85 blend"],
            ["handset included", "workshop flash", "switchable maps", "can bus", "standalone"],
        ),
        "Cooling": expand(
            [
                ("Aluminium radiator", 220, 980),
                ("Radiator fan shroud", 80, 360),
                ("Oil cooler kit", 180, 820),
                ("Thermostat", 20, 90),
                ("Coolant hose set", 40, 220),
                ("Header tank", 60, 280),
                ("Water pump", 80, 420),
                ("Transmission cooler", 120, 560),
            ],
            ["street", "track", "towing", "high capacity", "thick core", "thin core", "dual pass", "triple pass"],
            ["natural", "black finish", "polished", "raw"],
        ),
        "Drivetrain and clutch": expand(
            [
                ("Lightweight flywheel and clutch kit", 680, 2400),
                ("Clutch disc", 180, 720),
                ("Clutch pressure plate", 160, 680),
                ("Flywheel", 280, 1100),
                ("Short shifter", 140, 520),
                ("Driveshaft", 320, 1400),
                ("Gear set", 480, 2200),
                ("Differential bushing set", 40, 180),
                ("Clutch master cylinder", 70, 320),
            ],
            ["street", "track", "single plate", "twin plate", "organic", "ceramic puck", "sprung hub", "rigid hub", "paddle"],
            ["standard", "lightweight", "balanced", "undamped"],
        ),
        "Suspension": expand(
            [
                ("Coilover kit", 900, 4500),
                ("Lowering spring set", 220, 780),
                ("Shock absorber set", 320, 1600),
                ("Sway bar", 140, 620),
                ("Sway bar link set", 40, 180),
                ("Control arm set", 260, 1200),
                ("Strut brace", 80, 360),
                ("Bump steer kit", 120, 480),
                ("Camber kit", 80, 360),
                ("Bushing set", 50, 280),
            ],
            ["street", "track", "comfort", "fast road", "height adjustable", "inverted", "remote reservoir", "linear spring", "digressive", "helper spring"],
            ["black finish", "zinc", "powder coated", "anodised"],
        ),
        "Brakes": expand(
            [
                ("Front big brake kit", 1400, 5200),
                ("Rear brake kit", 900, 3200),
                ("Brake pad set", 60, 320),
                ("Slotted rotor pair", 180, 820),
                ("Braided brake hose set", 70, 280),
                ("Brake fluid", 20, 80),
                ("Master cylinder", 120, 480),
                ("Proportioning valve", 60, 240),
                ("Caliper rebuild kit", 40, 180),
            ],
            ["street", "track", "front axle", "rear axle", "4-piston", "6-piston", "drilled", "two piece", "floating", "road compound", "race compound"],
            ["natural", "black finish", "painted", "zinc plated"],
        ),
        "Wheels and tyres": expand(
            [
                ("Alloy wheel", 180, 900),
                ("Lightweight wheel set", 800, 2800),
                ("Performance tyre", 120, 520),
                ("Track tyre", 160, 640),
                ("Wheel spacer set", 40, 220),
                ("Wheel stud kit", 30, 160),
                ("Centre cap set", 20, 90),
                ("Tyre pressure sensor", 30, 140),
            ],
            ["15 inch", "16 inch", "17 inch", "18 inch", "19 inch", "flow formed", "forged barrel", "cast", "beadlock"],
            ["silver", "black finish", "polished", "bronze"],
        ),
        "Chassis and bracing": expand(
            [
                ("Strut tower brace", 90, 420),
                ("Lower arm brace", 80, 360),
                ("Subframe brace", 120, 540),
                ("Seam weld kit", 40, 180),
                ("Roll bar pad set", 30, 140),
                ("Chassis brace", 100, 480),
                ("Gearbox crossmember", 160, 720),
                ("Tunnel brace", 90, 380),
            ],
            ["front", "rear", "two point", "three point", "bolt-in", "weld-in", "adjustable", "straight"],
            ["black finish", "powder coated", "bare metal", "zinc"],
        ),
        "Aero": expand(
            [
                ("Front splitter", 180, 980),
                ("Rear wing", 320, 1800),
                ("Canard pair", 80, 360),
                ("Side skirt set", 160, 820),
                ("Bonnet vent", 60, 280),
                ("Diffuser panel", 200, 1100),
                ("Gurney flap", 40, 180),
            ],
            ["street", "track", "low mount", "tall mount", "endurance", "sprint"],
            ["unpainted", "black finish", "gloss", "satin"],
        ),
        "Nitrous": expand(
            [
                ("Nitrous plate kit", 420, 1600),
                ("Nitrous nozzle", 40, 180),
                ("Nitrous bottle", 180, 520),
                ("Nitrous solenoid", 80, 320),
                ("Bottle bracket", 30, 140),
                ("Purge kit", 60, 260),
                ("Window switch", 80, 340),
            ],
            ["50 hp jet range", "100 hp jet range", "150 hp jet range", "progressive", "single stage", "two stage", "wet"],
            ["natural", "black finish", "polished"],
        ),
        "Gauges and electronics": expand(
            [
                ("Boost gauge", 50, 280),
                ("Wideband gauge", 120, 480),
                ("Oil pressure gauge", 40, 240),
                ("Oil temperature gauge", 40, 240),
                ("Volt gauge", 30, 180),
                ("Shift light", 40, 220),
                ("Gauge pod", 30, 180),
                ("Wiring harness", 40, 320),
            ],
            ["52 mm", "60 mm", "digital", "peak recall", "electrical", "mechanical", "amber backlight", "white backlight"],
            ["black face", "white face", "silver bezel"],
        ),
        "Motorbike performance": expand(
            [
                ("Performance air cleaner kit", 80, 420),
                ("Fuel management tuner", 220, 980),
                ("Slip-on exhaust", 280, 1400),
                ("Full exhaust system", 600, 2400),
                ("Rear sprocket", 40, 180),
                ("Front sprocket", 20, 120),
                ("Drive chain kit", 80, 360),
                ("Rear shock", 320, 1600),
                ("Fork spring set", 80, 360),
                ("Brake pad set", 30, 180),
                ("Clutch kit", 120, 640),
                ("Ignition module", 80, 420),
                ("Handlebar", 60, 320),
                ("Air filter", 20, 90),
            ],
            ["street", "touring", "strip", "high-flow", "low mount", "mid mount", "quiet baffle", "open baffle"],
            ["natural", "black finish", "chrome", "polished"],
        ),
    }


SEED = [
    {
        "id": "chopper-springer-chrome",
        "name": "Springer front end (chrome)",
        "category": "Chopper",
        "subcategory": "",
        "price": 2800,
        "description": "Example chrome springer-style front end for a custom chopper. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "chopper-hardtail-frame",
        "name": "Hardtail frame",
        "category": "Chopper",
        "subcategory": "",
        "price": 4600,
        "description": "Example rigid hardtail frame for a custom chopper build. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "chopper-ape-hangers",
        "name": "Ape hanger handlebars",
        "category": "Chopper",
        "subcategory": "",
        "price": 650,
        "description": "Example tall ape hanger bars for a custom chopper. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "chopper-exhaust",
        "name": "Chopper exhaust pipes",
        "category": "Chopper",
        "subcategory": "",
        "price": 1400,
        "description": "Example upswept chopper exhaust. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "chopper-solo-seat",
        "name": "Solo seat",
        "category": "Chopper",
        "subcategory": "",
        "price": 480,
        "description": "Example solo seat for a chopper. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "chopper-forward-controls",
        "name": "Forward controls kit",
        "category": "Chopper",
        "subcategory": "",
        "price": 720,
        "description": "Example forward foot controls for a chopper. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/chopper.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-springer-front",
        "name": "Springer front end",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 3200,
        "description": "Example springer front end for a custom Harley-Davidson style chopper. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-wide-glide",
        "name": "Wide-glide front end",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 3400,
        "description": "Example wide-glide front end. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-ape-hangers",
        "name": "Ape hanger bars",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 680,
        "description": "Example ape hanger bars. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-forward-controls",
        "name": "Forward controls",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 760,
        "description": "Example forward controls. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-custom-exhaust",
        "name": "Custom exhaust",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 1600,
        "description": "Example custom exhaust. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "hd-solo-seat",
        "name": "Solo seat",
        "category": "Harley-Davidson",
        "subcategory": "",
        "price": 520,
        "description": "Example solo seat. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/harley-davidson.svg",
        "section": "motorbike",
    },
    {
        "id": "holley-4150-style-750",
        "name": "4150-style 750 CFM carburettor",
        "category": "Holley",
        "subcategory": "",
        "price": 890,
        "description": "Example 4150-style carburettor in a 750 CFM range. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "holley-600-cfm",
        "name": "600 CFM vacuum-secondary carburettor",
        "category": "Holley",
        "subcategory": "",
        "price": 720,
        "description": "Example carburettor in a 600 CFM range. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "holley-efi-throttle-body",
        "name": "EFI throttle body",
        "category": "Holley",
        "subcategory": "",
        "price": 1100,
        "description": "Example EFI throttle body for a Holley-style fuel system. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "holley-fuel-pump",
        "name": "Electric fuel pump",
        "category": "Holley",
        "subcategory": "",
        "price": 340,
        "description": "Example electric fuel pump. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "holley-regulator",
        "name": "Fuel pressure regulator",
        "category": "Holley",
        "subcategory": "",
        "price": 180,
        "description": "Example fuel pressure regulator. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "holley-hose-8an",
        "name": "Braided fuel hose kit, -8AN",
        "category": "Holley",
        "subcategory": "",
        "price": 220,
        "description": "Example braided hose kit in a -8AN size. Not a manufacturer part number or a quote.",
        "photo": "catalog/placeholders/holley.svg",
        "section": "car",
    },
    {
        "id": "car-cat-back",
        "name": "Cat-back exhaust system",
        "category": "Car parts",
        "subcategory": "",
        "price": 1450,
        "description": "Example cat-back exhaust for a road car. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
    {
        "id": "car-brake-pads",
        "name": "Street brake pad set",
        "category": "Car parts",
        "subcategory": "",
        "price": 220,
        "description": "Example street brake pad set. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
    {
        "id": "car-springs",
        "name": "Lowering spring set",
        "category": "Car parts",
        "subcategory": "",
        "price": 480,
        "description": "Example lowering spring set. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
    {
        "id": "car-wheels",
        "name": "Alloy wheel set, 17 inch",
        "category": "Car parts",
        "subcategory": "",
        "price": 1800,
        "description": "Example 17 inch alloy wheel set. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
    {
        "id": "car-radiator",
        "name": "Performance radiator",
        "category": "Car parts",
        "subcategory": "",
        "price": 420,
        "description": "Example radiator upgrade. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
    {
        "id": "car-shifter",
        "name": "Short-throw shifter",
        "category": "Car parts",
        "subcategory": "",
        "price": 310,
        "description": "Example short-throw shifter. Placeholder, not a specific product.",
        "photo": "catalog/placeholders/car-parts.svg",
        "section": "car",
    },
]

SEED_FILES = {
    "Chopper": "chopper.json",
    "Harley-Davidson": "harley-davidson.json",
    "Holley": "holley.json",
    "Car parts": "car-parts.json",
}


def stamp_seed(part: dict) -> dict:
    stamped = dict(part)
    stamped["example"] = True
    stamped["generated"] = False
    stamped["pricingStatus"] = "placeholder"
    stamped["affiliateUrl"] = ""
    return stamped


def write_json(path: Path, payload, pretty: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if pretty:
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    else:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")


def write_svg(path: Path, title: str, accent: str) -> None:
    safe = title.replace("&", "&amp;")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480" role="img" aria-label="{safe}">
  <rect width="640" height="480" fill="#E7ECF1"/>
  <rect x="20" y="20" width="600" height="440" rx="28" fill="#F4F5F2" stroke="{accent}" stroke-width="8"/>
  <circle cx="320" cy="180" r="52" fill="none" stroke="#2B2D31" stroke-width="8"/>
  <path d="M320 144 v72 M284 180 h72" stroke="{accent}" stroke-width="8" stroke-linecap="round"/>
  <text x="320" y="292" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="26" font-weight="700" fill="#2B2D31">{safe}</text>
  <text x="320" y="328" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#627068">ShopTheBuild</text>
</svg>
""",
        encoding="utf-8",
    )


def attach_checked_catalogue(index: dict) -> dict:
    """Keep the hand-checked Commodore file in the index when examples are regenerated."""
    path = CATALOG / "commodore.json"
    if not path.exists():
        return index
    parts = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parts, list):
        return index
    categories = [item for item in index.get("categories", []) if item.get("name") != "Commodore"]
    categories.insert(0, {
        "name": "Commodore",
        "section": "car",
        "file": "commodore.json",
        "count": len(parts),
        "public": True,
    })
    index["categories"] = categories
    return index


def build_index(groups: dict[str, list[dict]], performance: dict[str, list[dict]]) -> dict:
    categories = []
    for name, filename in SEED_FILES.items():
        parts = groups[name]
        categories.append({
            "name": name,
            "section": parts[0]["section"],
            "file": filename,
            "count": len(parts),
        })
    subs = []
    total = 0
    for sub_name, section, _target in PERFORMANCE_TARGETS:
        parts = performance[sub_name]
        total += len(parts)
        subs.append({
            "name": sub_name,
            "section": section,
            "file": f"performance/{slug(sub_name)}.json",
            "count": len(parts),
        })
    categories.append({
        "name": "Performance",
        "section": "mixed",
        "file": None,
        "count": total,
        "subcategories": subs,
    })
    return {
        "pricingNote": PRICING_NOTE,
        "pageSize": 24,
        "categories": categories,
    }


def generate() -> dict:
    started = time.perf_counter()
    pools = performance_pools()
    performance: dict[str, list[dict]] = {}
    for sub_name, section, target in PERFORMANCE_TARGETS:
        performance[sub_name] = performance_parts(sub_name, section, target, pools[sub_name])

    groups: dict[str, list[dict]] = defaultdict(list)
    for part in SEED:
        groups[part["category"]].append(stamp_seed(part))

    if PLACEHOLDERS.exists():
        for old in PLACEHOLDERS.glob("*.svg"):
            old.unlink()
    titles = ["generic", "chopper", "harley-davidson", "holley", "car-parts"]
    titles += [slug(name) for name, _section, _target in PERFORMANCE_TARGETS]
    for index, title in enumerate(titles):
        label = title.replace("-", " ").title() if title != "generic" else "Part photo"
        write_svg(PLACEHOLDERS / f"{title}.svg", label, ACCENTS[index % len(ACCENTS)])

    for name, filename in SEED_FILES.items():
        write_json(CATALOG / filename, groups[name], pretty=True)
    for sub_name, _section, _target in PERFORMANCE_TARGETS:
        write_json(
            CATALOG / "performance" / f"{slug(sub_name)}.json",
            performance[sub_name],
            pretty=False,
        )

    index = attach_example_catalogues(attach_checked_catalogue(build_index(groups, performance)), write=True)
    write_json(CATALOG / "index.json", index, pretty=True)

    all_parts = [part for name in SEED_FILES for part in groups[name]]
    all_parts += [part for _name, parts in performance.items() for part in parts]
    ids = [part["id"] for part in all_parts]
    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate part ids")

    elapsed = time.perf_counter() - started
    by_category = {name: len(groups[name]) for name in SEED_FILES}
    by_category["Performance"] = sum(len(parts) for parts in performance.values())
    by_sub = {name: len(parts) for name, parts in performance.items()}
    by_section = defaultdict(int)
    for part in all_parts:
        by_section[part["section"]] += 1
    report = {
        "seconds": round(elapsed, 4),
        "total": len(all_parts),
        "byCategory": by_category,
        "bySubcategory": by_sub,
        "bySection": dict(by_section),
        "performanceSection": {
            "car": sum(1 for parts in performance.values() for part in parts if part["section"] == "car"),
            "motorbike": sum(1 for parts in performance.values() for part in parts if part["section"] == "motorbike"),
        },
    }
    write_json(CATALOG / "generation-report.json", report, pretty=True)
    return report


def apply_combined(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    parts = data["parts"] if isinstance(data, dict) and "parts" in data else data
    if not isinstance(parts, list):
        raise SystemExit("Combined catalogue must be a list or an object with parts")
    groups: dict[str, list[dict]] = defaultdict(list)
    performance: dict[str, list[dict]] = defaultdict(list)
    for part in parts:
        if not isinstance(part, dict) or not part.get("name") or not part.get("category"):
            raise SystemExit("Each part needs a name and category")
        if not part.get("pricingStatus"):
            part["pricingStatus"] = "placeholder"
        if "affiliateUrl" not in part or part.get("affiliateUrl") is None:
            part["affiliateUrl"] = ""
        if part["category"] == "Performance":
            performance[part.get("subcategory") or "Other"].append(part)
        else:
            groups[part["category"]].append(part)

    perf_dir = CATALOG / "performance"
    if perf_dir.exists():
        for old in perf_dir.glob("*.json"):
            old.unlink()
    for filename in SEED_FILES.values():
        target = CATALOG / filename
        if target.exists():
            target.unlink()

    categories = []
    for name, filename in list(SEED_FILES.items()):
        items = groups.pop(name, [])
        write_json(CATALOG / filename, items, pretty=True)
        categories.append({
            "name": name,
            "section": items[0]["section"] if items else "car",
            "file": filename,
            "count": len(items),
        })
    for name, items in groups.items():
        filename = f"{slug(name)}.json"
        write_json(CATALOG / filename, items, pretty=True)
        categories.append({
            "name": name,
            "section": items[0].get("section", "car"),
            "file": filename,
            "count": len(items),
        })
    subs = []
    total = 0
    for sub_name in sorted(performance):
        items = performance[sub_name]
        total += len(items)
        filename = f"performance/{slug(sub_name)}.json"
        write_json(CATALOG / filename, items, pretty=False)
        sections = {part.get("section") for part in items}
        subs.append({
            "name": sub_name,
            "section": "motorbike" if sections == {"motorbike"} else "car" if sections == {"car"} else "mixed",
            "file": filename,
            "count": len(items),
        })
    categories.append({
        "name": "Performance",
        "section": "mixed",
        "file": None,
        "count": total,
        "subcategories": subs,
    })
    note = data.get("pricingNote", PRICING_NOTE) if isinstance(data, dict) else PRICING_NOTE
    index = attach_example_catalogues(
        attach_checked_catalogue({"pricingNote": note, "pageSize": 24, "categories": categories}),
        write=False,
    )
    write_json(CATALOG / "index.json", index, pretty=True)
    print(f"Applied {len(parts)} parts into {CATALOG}")


def print_report(report: dict) -> None:
    total_bytes = sum(path.stat().st_size for path in CATALOG.rglob("*") if path.is_file())
    print(f"Generation seconds: {report['seconds']}")
    print(f"Total parts: {report['total']}")
    print(f"Catalog bytes: {total_bytes}")
    print("By category:")
    for name, count in report["byCategory"].items():
        print(f"  {name}: {count}")
    print("Performance subcategories:")
    for name, _section, _target in PERFORMANCE_TARGETS:
        print(f"  {name}: {report['bySubcategory'][name]}")
    print("By section:")
    for name, count in sorted(report["bySection"].items()):
        print(f"  {name}: {count}")
    print("Performance section split:")
    for name, count in report["performanceSection"].items():
        print(f"  {name}: {count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate or apply the ShopTheBuild catalogue")
    parser.add_argument("--apply", help="Split a combined catalog.json into frontend/catalog/")
    parser.add_argument("--vehicles-only", action="store_true", help="Rewrite example Japanese and Ford catalogues only")
    args = parser.parse_args()
    if args.apply and args.vehicles_only:
        raise SystemExit("Use either --apply or --vehicles-only")
    if args.vehicles_only:
        print_vehicle_report(write_vehicle_examples())
        index_path = CATALOG / "index.json"
        if index_path.exists():
            index = attach_example_catalogues(json.loads(index_path.read_text(encoding="utf-8")), write=False)
            write_json(index_path, index, pretty=True)
        return
    if args.apply:
        apply_combined(Path(args.apply))
        return
    report = generate()
    print_report(report)


if __name__ == "__main__":
    main()
