import unittest
import tempfile
from pathlib import Path
from garage_store import Garage
from ai_build_policy import vehicle_key

class GarageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=str(Path(self.tmp.name)/"garage.db")
        self.g=Garage(self.path)
        self.v=vehicle_key("VIC","ABC123")
    def test_persistence(self):
        i=self.g.save("alice",self.v,{"parts":[]})
        self.assertEqual(Garage(self.path).list("alice")[0]["id"],i)
    def test_isolation(self):
        self.g.save("alice",self.v,{"parts":[]})
        self.assertEqual(self.g.list("bob"),[])
    def test_delete_isolation(self):
        i=self.g.save("alice",self.v,{})
        self.assertFalse(self.g.delete("bob",i))
        self.assertTrue(self.g.delete("alice",i))
        self.assertEqual(self.g.list("alice"),[])
    def test_vehicle(self):
        self.g.save("alice",self.v,{"total":110})
        r=self.g.list("alice")[0]
        self.assertEqual((r["state"],r["plate"],r["vin"],r["report"]),("VIC","ABC123","",{"total":110}))
    def test_auth_required(self):
        for action in (lambda:self.g.save("",self.v,{}),lambda:self.g.list(""),lambda:self.g.delete("","x")):
            with self.assertRaises(PermissionError): action()
