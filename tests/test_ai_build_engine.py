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

    def test_multi_part_budget_and_unverified_candidates_across_goals(self):
        from ai_build_policy import BUILD_MODES
        parts = [dict(id=str(i),price_cents=1000+i,fitment_verified=i<24)
                 for i in range(32)]
        ids = [str(i) for i in range(12)]
        limit = sum(p['price_cents'] for p in parts[:12])
        for mode in BUILD_MODES:
            with self.subTest(mode=mode):
                request = dict(self.request,mode=mode,budget_cents=limit)
                result = generate_build(request,parts,transport=lambda body:self.response(ids))
                self.assertEqual(result['parts_total_cents'],limit)
                for invalid in (ids+['12'],ids+['0'],['24']):
                    with self.assertRaises(ValueError):
                        generate_build(request,parts,transport=lambda body:self.response(invalid))

    def test_mode_restrictions_and_mutually_exclusive_alternatives(self):
        pads = [dict(id=name,price_cents=1000,fitment_verified=True,
                     alternative_group='front pads',approved_modes=modes)
                for name,modes in [('road',['street']),('track',['track']),('other',['track']),
                                   ('invalid','track'),('unknown',[])]]
        for part in ('road','invalid','unknown'):
            with self.assertRaises(ValueError):
                generate_build(dict(self.request,mode='track'),pads,
                               transport=lambda body:self.response([part]))
        with self.assertRaisesRegex(ValueError,'Conflicting alternatives'):
            generate_build(dict(self.request,mode='track'),pads,
                           transport=lambda body:self.response(['track','other']))
        valid = generate_build(dict(self.request,mode='street'),pads,
                               transport=lambda body:self.response(['road']))
        self.assertEqual(valid['parts_total_cents'],1000)

    def test_one_budget_correction_revalidates_without_trimming(self):
        from unittest.mock import Mock
        for ids in (['a'], ['a','b'], ['c']):
            transport = Mock(side_effect=[self.response(['a','b']), self.response(ids)])
            if ids == ['a']:
                report = generate_build(self.request,self.parts,transport=transport)
                self.assertEqual(report['parts_total_cents'],6000)
            else:
                with self.assertRaises(ValueError):
                    generate_build(self.request,self.parts,transport=transport)
            self.assertEqual(transport.call_count,2)
        rejected = Mock(return_value=self.response(['c']))
        with self.assertRaises(ValueError):
            generate_build(self.request,self.parts,transport=rejected)
        rejected.assert_called_once()
