"""Fail-closed server catalogue filter. Only reviewed AU fitment and priced stock."""
def verified_parts(identity, records):
    def norm(v):
        return str(v or "").strip().casefold()
    fields=("make","model","engine","body","emissions")
    if not all(norm(identity.get(k)) for k in fields):
        return []
    try:
        year=int(identity["year"])
    except (KeyError,ValueError,TypeError):
        return []
    result=[]
    for part in records:
        if part.get("reviewed") is not True or part.get("market")!="AU":
            continue
        if not part.get("source_url","").startswith("https://"):
            continue
        if not all(norm(part.get(k))==norm(identity[k]) for k in fields):
            continue
        if year not in part.get("years",[]):
            continue
        price=part.get("price_cents")
        if type(price) is not int or price<=0 or part.get("currency")!="aud" or not part.get("id"):
            continue
        result.append(dict(part,fitment_verified=True))
    return result
