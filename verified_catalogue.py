"""Fail-closed server catalogue filter. Only reviewed AU fitment and priced stock."""
def verified_parts(identity, records):
    def norm(v):
        return str(v or "").strip().casefold()
    fields=("make","model","engine","body","emissions","variant")
    if not all(norm(identity.get(k)) for k in fields):
        return []
    raw_year = str(identity.get("year", ""))
    if len(raw_year) != 4 or not raw_year.isascii() or not raw_year.isdigit():
        return []
    year = int(raw_year)
    result=[]
    for part in records:
        if part.get("availability") != "in_stock" or part.get("fitment_conditions") != []:
            continue
        if part.get("reviewed") is not True or part.get("market")!="AU":
            continue
        if not part.get("source_url","").startswith("https://"):
            continue
        if not all(norm(part.get(k))==norm(identity[k]) for k in fields):
            continue
        if not isinstance(part.get("years"), list) or not any(type(y) is int and y == year for y in part["years"]):
            continue
        price=part.get("price_cents")
        if type(price) is not int or price<=0 or part.get("currency")!="aud" or not part.get("id"):
            continue
        result.append(dict(part,fitment_verified=True))
    return result
