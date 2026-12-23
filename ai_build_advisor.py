"""Server-side build recommendation guardrails; no network or payment side effects."""
from ai_build_policy import BUILD_MODES

class OverBudget(ValueError):
    """A known, non-duplicate selection that exceeds the requested parts spend."""


def advisor_input(request, verified_parts):
    """Only pass server-verified fitment records, never browser-supplied parts."""
    if request["mode"] not in BUILD_MODES:
        raise ValueError("Unknown mode")
    parts = []
    for p in verified_parts:
        if p.get("fitment_verified") is not True:
            continue
        if "approved_modes" in p and (not isinstance(p["approved_modes"], list)
                                      or request["mode"] not in p["approved_modes"]):
            continue
        price = p.get("price_cents")
        if type(price) is not int or price <= 0 or price > request["budget_cents"]:
            continue
        if not p.get("id"):
            continue
        parts.append({k:p[k] for k in ("id","name","price_cents","category","estimated_kw","manufacturer","part_number","price_source","purchase_url","alternative_group","fitment_source","verified_at") if k in p})
    return {"approved_sets":request.get("approved_sets", []), "mode":request["mode"], "identity":request["identity"],
            "budget_cents":request["budget_cents"], "parts":parts,
            "instructions":("Select only listed part IDs, each at most once. "
                            "Add price_cents for all selected items. The sum must be at most budget_cents. "
                            "Select the smallest useful set. Leave room for labour if possible. Never combine alternatives for the same position. "
                            "Exclude track-only parts and unconfirmed road fitment for non-track goals. "
                            "For track use prioritise braking, cooling and safety before power. "
                            "Street builds require road compliance and emissions checks. Track builds require event eligibility and thermal margin. Safe power prioritises reliability; maximum power requires supporting modifications; best value prioritises benefit per dollar. Never invent fitment, prices or power gains. Flag legal, emissions, tuning and installation requirements. Do not add individual power gains as guaranteed combined gains.")}

def validate_selection(payload, selected_ids):
    if not isinstance(selected_ids,list) or any(not isinstance(i,str) for i in selected_ids):
        raise ValueError("Invalid selection")
    if len(set(selected_ids)) != len(selected_ids):
        raise ValueError("Duplicate parts")
    allowed = {p["id"]:p for p in payload["parts"]}
    if any(i not in allowed for i in selected_ids):
        raise ValueError("Unverified part")
    chosen = [allowed[i] for i in selected_ids]
    groups = [p["alternative_group"] for p in chosen if p.get("alternative_group")]
    if len(set(groups)) != len(groups):
        raise ValueError("Conflicting alternatives")
    total = sum(p["price_cents"] for p in chosen)
    if total > payload["budget_cents"]:
        raise OverBudget("Parts exceed budget")
    return {"parts":chosen,"parts_total_cents":total,"currency":"aud",
            "notice":"Parts estimate only; installation, tuning and supporting modifications may cost extra. Confirm combined fitment and road legality before purchase."}
