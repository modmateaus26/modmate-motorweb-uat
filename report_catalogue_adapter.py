"""Server-side catalogue adapter for build_report_service.create_report.
Research candidates are never promoted automatically.
"""
import json
from pathlib import Path
from verified_parts_catalogue import verified_parts

CATALOGUE = Path(__file__).with_name("approved_report_parts.json")

def report_catalogue(identity):
    if not CATALOGUE.is_file():
        return []
    data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("status") != "approved_for_reports":
        return []
    records = data.get("parts")
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        return []
    # Conditional fitment is excluded until a trusted resolver can check it.
    eligible = [r for r in records if r.get("fitment_conditions") == []
                and r.get("availability") == "in_stock"]
    return verified_parts(identity, eligible)
