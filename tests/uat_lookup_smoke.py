"""Opt-in read-only checks of the eight MotorWeb UAT examples only."""
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import TEST_VEHICLES

ENDPOINT = "https://modmate-motorweb-uat.onrender.com/api/motorweb/lookup"


def candidates(**query):
    with urlopen(ENDPOINT + "?" + urlencode(query), timeout=45) as response:
        rows = json.load(response)["vehicles"]
    assert rows and all(r.get("make") and r.get("model") for r in rows)
    return rows


if __name__ == "__main__":
    for (state, plate), vin in TEST_VEHICLES.items():
        plates = candidates(plate=plate, jurisdiction=state)
        vins = candidates(vin=vin)
        print(state, plate, "plate matches", len(plates), "VIN matches", len(vins),
              "exact engine present", bool(vins[0].get("engine")), flush=True)
        assert len(vins) == 1 and vins[0] in plates, (state, plate)
