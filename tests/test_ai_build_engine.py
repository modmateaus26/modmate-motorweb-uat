import unittest
from unittest.mock import patch
import json
from ai_build_engine import generate_build

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.request={"mode":"best_value","identity":{"make":"Audi","model":"S3"},"budget_cents":10000}
        self.parts=[{"id":"a","price_cents":6000,"fitment_verified":True},{"id":"b","price_cents":5000,"fitment_verified":True},{"id":"c","price_cents":100,"fitment_verified":False}]
    def response(self, ids):
        return {"choices":[{"message":{"content":json.dumps({"selected_ids":ids})}}]}
    def test_valid(self):
        self.assertEqual(generate_build(self.request,self.parts,transport=lambda b:self.response(["a"]))["parts_total_cents"],6000)
    def test_unverified(self):
        with self.assertRaises(ValueError):
            generate_build(self.request,self.parts,transport=lambda b:self.response(["c"]))
    def test_over_budget(self):
        with self.assertRaises(ValueError):
            generate_build(self.request,self.parts,transport=lambda b:self.response(["a","b"]))
    def test_disabled(self):
        with patch.dict("os.environ",{"AI_BUILD_ENABLED":"false"}):
            with self.assertRaises(RuntimeError):
                generate_build(self.request,self.parts)
    def test_empty(self):
        self.assertEqual(generate_build(self.request,[],transport=lambda b:self.fail("Unexpected provider call"))["parts"],[])
    def test_malformed(self):
        with self.assertRaises(ValueError):
            generate_build(self.request,self.parts,transport=lambda b:{"choices":[{"message":{"content":"not json"}}]})
    def test_provider_payload(self):
        def transport(body):
            payload=json.loads(body["messages"][1]["content"])
            self.assertEqual([p["id"] for p in payload["parts"]],["a","b"])
            self.assertEqual(payload["mode"],"best_value")
            return self.response(["a"])
        generate_build(self.request,self.parts,transport=transport)
