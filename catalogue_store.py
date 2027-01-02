"""Load reviewed catalogue records from a server-controlled JSON file."""
import json
from pathlib import Path
from verified_catalogue import verified_parts

class Catalogue:
    def __init__(self,path):
        self.path=Path(path)
    def __call__(self,identity):
        with self.path.open(encoding="utf-8") as f:
            records=json.load(f)
        if not isinstance(records,list) or any(not isinstance(p,dict) for p in records):
            raise ValueError("Invalid catalogue format")
        return verified_parts(identity,records)
