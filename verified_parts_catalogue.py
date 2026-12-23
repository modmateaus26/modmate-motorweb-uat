"""Trusted server catalogue filtering. No inferred fitment or browser input."""
from urllib.parse import urlsplit

FIELDS = ("make", "model", "year", "engine", "body", "variant")

def identity_key(identity):
    values = tuple(str(identity.get(k) or "").strip().casefold() for k in FIELDS)
    if not all(values) or len(values[2]) != 4 or not values[2].isascii() or not values[2].isdigit():
        raise ValueError("Exact vehicle identity and variant required")
    return values

def verified_parts(identity, records):
    key = identity_key(identity)
    result = []
    seen = set()
    for record in records:
        if record.get("fitment_verified") is not True:
            continue
        try:
            if identity_key(record["identity"]) != key:
                continue
            source = urlsplit(record["fitment_source"])
            if source.scheme != "https" or not source.hostname:
                continue
            if not all(str(record.get(k) or "").strip() for k in ("id","name","manufacturer","part_number","category","price_source","verified_at")):
                continue
            price = record.get("price_cents")
            if type(price) is not int or price <= 0 or record.get("currency") != "aud":
                continue
            if record["id"] in seen:
                raise ValueError("Duplicate catalogue identifier")
            seen.add(record["id"])
            result.append(dict(record))
        except (KeyError, TypeError, AttributeError):
            continue
    return result
