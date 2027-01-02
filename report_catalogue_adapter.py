"""Server-side catalogue adapter for build_report_service.create_report.
Research candidates are never promoted automatically.
"""
import json
from pathlib import Path
from verified_parts_catalogue import verified_parts

CATALOGUE = Path(__file__).with_name("approved_report_parts.json")

def report_catalogue(identity, *, staging_factory_airbox_fixture=False):
    if not CATALOGUE.is_file():
        return []
    data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("status") != "approved_for_reports":
        return []
    records = data.get("parts")
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        return []
    # Only an explicit server-owned staging fixture can satisfy this condition.
    # Reject extra metadata, including any indication of modifications.
    fixture = staging_factory_airbox_fixture is True and identity in (
        dict(make="Toyota", model="86", year=2015, engine="FA20D", body="coupe",
             variant=variant, source="staging pilot fixture")
        for variant in ("GT", "GTS")
    )
    eligible = [r for r in records if (r.get("fitment_conditions") == [] or (fixture and r.get("fitment_conditions") == ["Compatible factory airbox confirmed"]))
                and r.get("availability") == "in_stock"]
    return verified_parts(identity, eligible)
