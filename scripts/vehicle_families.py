"""Example catalogues and generation rows for Japanese makes and Ford.

These rows identify a make, model and generation. They do not state a
checked fitment or a real price. Prices use the same placeholder figures
as the other example catalogue rows.

  python3 scripts/generate_catalog.py --vehicles-only
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "frontend" / "catalog"
GENERATIONS_JS = ROOT / "frontend" / "vehicle-generations.js"

PRICING_NOTE = (
    "Example pricing. These figures are placeholders until they are updated. Not a quote."
)
ENGINE = "Engine varies by variant — confirm build plate"
FITMENT = (
    "Example listing only. Not read from a retailer page. Do not use it as fitment."
)

SPORT = ["Intake", "Exhaust", "Suspension", "Brakes", "Cooling", "Engine", "Wheels"]
UTE = ["Intake", "Exhaust", "Suspension", "Brakes", "Cooling", "Drivetrain"]
SUV = ["Intake", "Exhaust", "Suspension", "Brakes", "Cooling", "Drivetrain"]
AWD = ["Intake", "Exhaust", "Suspension", "Brakes", "Cooling", "Drivetrain", "Engine", "Wheels"]
FALCON = ["Intake", "Exhaust", "Suspension", "Brakes", "Cooling", "Engine", "Drivetrain", "Wheels"]

GROUP_PRICE = {
    "Intake": 380,
    "Exhaust": 1450,
    "Suspension": 480,
    "Brakes": 220,
    "Cooling": 420,
    "Engine": 900,
    "Drivetrain": 640,
    "Wheels": 1800,
}
GROUP_GRAPHIC = {
    "Intake": "catalog/graphics/engine.svg",
    "Exhaust": "catalog/graphics/exhaust.svg",
    "Suspension": "catalog/graphics/suspension.svg",
    "Brakes": "catalog/graphics/brakes.svg",
    "Cooling": "catalog/graphics/engine.svg",
    "Engine": "catalog/graphics/engine.svg",
    "Drivetrain": "catalog/graphics/exterior.svg",
    "Wheels": "catalog/graphics/exterior.svg",
}

# selector=True adds a generation to the planner. Existing badge rows stay.
# Catalogue-only rows use the model name already in the planner.
FAMILIES: list[dict] = [
    {
        "make": "Toyota",
        "models": [
            ("86 ZN6", "2012–2021", ["Coupe"], SPORT, True),
            ("GR86", None, None, SPORT, False),
            ("Supra JZA70", None, None, SPORT, False),
            ("Supra JZA80", None, None, SPORT, False),
            ("GR Supra", None, None, SPORT, False),
            ("Hilux N70", "2005–2015", ["Dual-cab ute"], UTE, True),
            ("Hilux N80", "2015–2024", ["Dual-cab ute"], UTE, True),
            ("LandCruiser 100", "1998–2007", ["Wagon", "SUV / 4WD"], SUV, True),
            ("LandCruiser 200", None, None, SUV, False),
            ("LandCruiser 70 V8", None, None, SUV, False),
            ("LandCruiser 300", None, None, SUV, False),
            ("Corolla Sportivo", None, None, SPORT, False),
            ("Corolla E170", "2012–2018", ["Hatchback", "Sedan"], SPORT, True),
            ("Corolla E210", "2018–2024", ["Hatchback", "Sedan"], SPORT, True),
            ("Corolla GR", None, None, SPORT, False),
        ],
    },
    {
        "make": "Nissan",
        "models": [
            ("Skyline R32", "1989–1994", ["Coupe", "Sedan"], SPORT, True),
            ("Skyline R33", "1993–1998", ["Coupe", "Sedan"], SPORT, True),
            ("Skyline R34", "1998–2002", ["Coupe", "Sedan"], SPORT, True),
            ("Silvia S13", "1988–1994", ["Coupe"], SPORT, True),
            ("Silvia S14", "1993–2000", ["Coupe"], SPORT, True),
            ("Silvia S15", "1999–2002", ["Coupe"], SPORT, True),
            ("350Z", None, None, SPORT, False),
            ("370Z", None, None, SPORT, False),
            ("Patrol GU", "1997–2016", ["SUV / 4WD"], SUV, True),
            ("Patrol Y62", None, None, SUV, False),
            ("Navara D22", "1997–2015", ["Dual-cab ute"], UTE, True),
            ("Navara D40", None, None, UTE, False),
            ("Navara D23", "2015–2024", ["Dual-cab ute"], UTE, True),
        ],
    },
    {
        "make": "Mazda",
        "models": [
            ("MX-5 NA", None, None, SPORT, False),
            ("MX-5 NB", None, None, SPORT, False),
            ("MX-5 NC", None, None, SPORT, False),
            ("MX-5 ND", "2015–2024", ["Convertible"], SPORT, True),
            ("RX-7 FC", "1986–1991", ["Coupe"], SPORT, True),
            ("RX-7 Series 6–8", None, None, SPORT, False),
            ("RX-8", None, None, SPORT, False),
            ("Mazda3 BK", "2004–2009", ["Hatchback", "Sedan"], SPORT, True),
            ("Mazda3 BL", "2009–2013", ["Hatchback", "Sedan"], SPORT, True),
            ("Mazda3 BM", "2014–2016", ["Hatchback", "Sedan"], SPORT, True),
            ("Mazda3 BN", "2016–2019", ["Hatchback", "Sedan"], SPORT, True),
            ("Mazda3 BP", "2019–2024", ["Hatchback", "Sedan"], SPORT, True),
            ("BT-50 UN", "2006–2011", ["Dual-cab ute"], UTE, True),
            ("BT-50 UP", "2011–2020", ["Dual-cab ute"], UTE, True),
            ("BT-50 TF", "2021–2024", ["Dual-cab ute"], UTE, True),
        ],
    },
    {
        "make": "Subaru",
        "models": [
            ("WRX GC8", None, None, AWD, False),
            ("WRX GD", None, None, AWD, False),
            ("WRX GR/GV", None, None, AWD, False),
            ("WRX", None, None, AWD, False),
            ("WRX VB", None, None, AWD, False),
            ("WRX STI GC8", None, None, AWD, False),
            ("WRX STI GD", None, None, AWD, False),
            ("WRX STI GR/GV", None, None, AWD, False),
            ("WRX STI VA", None, None, AWD, False),
            ("BRZ ZC6", None, None, SPORT, False),
            ("BRZ ZD8", None, None, SPORT, False),
            ("Forester SG", "2002–2008", ["SUV / 4WD"], SUV, True),
            ("Forester SH", "2008–2012", ["SUV / 4WD"], SUV, True),
            ("Forester SJ", "2012–2018", ["SUV / 4WD"], SUV, True),
            ("Forester SK", "2018–2024", ["SUV / 4WD"], SUV, True),
        ],
    },
    {
        "make": "Mitsubishi",
        "models": [
            ("Lancer Evolution VI", None, None, AWD, False),
            ("Lancer Evolution VII–IX", None, None, AWD, False),
            ("Lancer Evolution X", None, None, AWD, False),
            ("Triton ML", "2006–2008", ["Dual-cab ute"], UTE, True),
            ("Triton MN", "2009–2015", ["Dual-cab ute"], UTE, True),
            ("Triton MQ", "2015–2018", ["Dual-cab ute"], UTE, True),
            ("Triton MR", "2018–2024", ["Dual-cab ute"], UTE, True),
            ("Pajero NP", "2002–2006", ["SUV / 4WD"], SUV, True),
            ("Pajero NS", "2006–2009", ["SUV / 4WD"], SUV, True),
            ("Pajero NT", "2009–2014", ["SUV / 4WD"], SUV, True),
            ("Pajero NW", "2015–2021", ["SUV / 4WD"], SUV, True),
        ],
    },
    {
        "make": "Honda",
        "models": [
            ("Civic EG", "1992–1995", ["Hatchback"], SPORT, True),
            ("Civic EK", "1996–2000", ["Hatchback", "Sedan"], SPORT, True),
            ("Civic FD", "2006–2011", ["Sedan"], SPORT, True),
            ("Civic FB", "2012–2016", ["Sedan", "Hatchback"], SPORT, True),
            ("Civic FK", "2016–2021", ["Hatchback", "Sedan"], SPORT, True),
            ("Civic FL", "2022–2024", ["Hatchback"], SPORT, True),
            ("Integra DC2", "1993–2001", ["Coupe"], SPORT, True),
            ("Integra DC5", "2001–2006", ["Coupe"], SPORT, True),
        ],
    },
    {
        "make": "Ford",
        "models": [
            ("Falcon BA", "2002–2005", ["Sedan", "Ute"], FALCON, True),
            ("Falcon BF", "2005–2008", ["Sedan", "Ute"], FALCON, True),
            ("Falcon FG", "2008–2014", ["Sedan", "Ute"], FALCON, True),
            ("Falcon FG X", "2014–2016", ["Sedan", "Ute"], FALCON, True),
            ("Territory SY", "2004–2011", ["SUV / 4WD"], SUV, True),
            ("Territory SZ", "2011–2016", ["SUV / 4WD"], SUV, True),
            ("Ranger PX", "2011–2015", ["Dual-cab ute"], UTE, True),
            ("Ranger PX2", "2015–2018", ["Dual-cab ute"], UTE, True),
            ("Ranger PX3", "2018–2022", ["Dual-cab ute"], UTE, True),
            ("Ranger Next-Gen", "2022–2024", ["Dual-cab ute"], UTE, True),
            ("Mustang S550", "2015–2023", ["Coupe", "Convertible"], SPORT, True),
            ("Mustang S650", "2024", ["Coupe"], SPORT, True),
            ("Focus ST Mk3", "2012–2018", ["Hatchback"], SPORT, True),
            ("Focus ST Mk4", "2020–2023", ["Hatchback"], SPORT, True),
            ("Focus RS", None, None, SPORT, False),
        ],
    },
]


def slug(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in {" ", "-", "/", "–", "—"}:
            out.append("-")
    collapsed = "".join(out)
    while "--" in collapsed:
        collapsed = collapsed.replace("--", "-")
    return collapsed.strip("-")


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def iter_models():
    for family in FAMILIES:
        for name, period, bodies, groups, selector in family["models"]:
            yield {
                "make": family["make"],
                "name": name,
                "period": period,
                "bodies": bodies,
                "groups": list(groups),
                "selector": selector,
            }


def parts_for(make: str, models: list[dict]) -> list[dict]:
    parts = []
    seen = set()
    for model in models:
        for group in model["groups"]:
            part_id = f"ex-{slug(make)}-{slug(model['name'])}-{slug(group)}"
            if part_id in seen:
                raise SystemExit(f"Duplicate example part id: {part_id}")
            seen.add(part_id)
            price = GROUP_PRICE[group]
            parts.append({
                "id": part_id,
                "name": f"Example {group.lower()} part",
                "category": make,
                "subcategory": group,
                "make": make,
                "models": [model["name"]],
                "group": group,
                "price": price,
                "priceLabel": f"Example price · ${price:,}",
                "priceNote": PRICING_NOTE,
                "description": (
                    f"Example {group.lower()} category for a {make} {model['name']}. "
                    "Placeholder listing, not a specific product and not a checked fitment."
                ),
                "fitment": FITMENT,
                "photo": "",
                "graphic": GROUP_GRAPHIC[group],
                "imageKind": "graphic",
                "section": "car",
                "example": True,
                "generated": True,
                "public": False,
                "pricingStatus": "placeholder",
                "affiliateUrl": "",
            })
    return parts


def selector_rows() -> list[dict]:
    rows = []
    seen = set()
    for model in iter_models():
        if not model["selector"]:
            continue
        key = (model["make"], model["name"])
        if key in seen:
            raise SystemExit(f"Duplicate selector model: {key}")
        seen.add(key)
        if not model["period"] or not model["bodies"]:
            raise SystemExit(f"Selector model needs a period and body styles: {key}")
        rows.append({
            "make": model["make"],
            "model": model["name"],
            "period": model["period"],
            "engine": ENGINE,
            "kw": None,
            "bodyStyles": model["bodies"],
        })
    return rows


def write_generations_js(rows: list[dict]) -> None:
    body = json.dumps(rows, indent=1, ensure_ascii=False)
    GENERATIONS_JS.write_text(
        "/* Generation rows for Japanese makes and Ford.\n"
        "   Identifying a car does not confirm an engine, a part or a fitment.\n"
        "   Written by scripts/generate_catalog.py --vehicles-only. */\n"
        "addVehicleCatalogueRows(" + body + ");\n",
        encoding="utf-8",
    )


def write_vehicle_examples() -> dict:
    """Write example catalogue files and the planner generation rows."""
    by_make: dict[str, list[dict]] = {}
    for model in iter_models():
        by_make.setdefault(model["make"], []).append(model)

    makes = []
    total_parts = 0
    group_names = []
    for family in FAMILIES:
        make = family["make"]
        models = by_make[make]
        parts = parts_for(make, models)
        filename = f"vehicles/{slug(make)}.json"
        _write_json(CATALOG / filename, parts)
        groups = []
        for model in models:
            for group in model["groups"]:
                if group not in groups:
                    groups.append(group)
        for group in groups:
            if group not in group_names:
                group_names.append(group)
        total_parts += len(parts)
        makes.append({
            "name": make,
            "slug": slug(make),
            "file": filename,
            "section": "car",
            "example": True,
            "public": False,
            "count": len(parts),
            "models": [model["name"] for model in models],
            "selectorModels": [model["name"] for model in models if model["selector"]],
            "groups": groups,
        })

    rows = selector_rows()
    write_generations_js(rows)
    summary = {
        "pricingNote": PRICING_NOTE,
        "label": "Example listing. Not checked fitment. Placeholder price, not a quote.",
        "makes": makes,
        "partCount": total_parts,
        "selectorCount": len(rows),
        "modelCount": sum(len(item["models"]) for item in makes),
        "groups": group_names,
    }
    _write_json(CATALOG / "vehicle-families.json", summary)
    return summary


def attach_example_catalogues(index: dict, write: bool = False) -> dict:
    """Keep example vehicle catalogues on the index without mixing them into checked categories."""
    summary_path = CATALOG / "vehicle-families.json"
    if write or not summary_path.exists():
        summary = write_vehicle_examples()
    else:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    index = dict(index)
    index["exampleCatalogues"] = {
        "pricingNote": summary.get("pricingNote", PRICING_NOTE),
        "label": summary.get("label", ""),
        "partCount": summary.get("partCount", 0),
        "modelCount": summary.get("modelCount", 0),
        "makes": [
            {
                "name": make["name"],
                "slug": make["slug"],
                "file": make["file"],
                "count": make["count"],
                "example": True,
                "public": False,
            }
            for make in summary.get("makes", [])
        ],
    }
    return index


def print_vehicle_report(summary: dict) -> None:
    print(f"Example vehicle parts: {summary['partCount']}")
    print(f"Catalogue models: {summary['modelCount']}")
    print(f"New selector generations: {summary['selectorCount']}")
    print("By make:")
    for make in summary["makes"]:
        print(f"  {make['name']}: {len(make['models'])} models, {make['count']} example parts, groups: {', '.join(make['groups'])}")
        if make["selectorModels"]:
            print(f"    selector: {', '.join(make['selectorModels'])}")
