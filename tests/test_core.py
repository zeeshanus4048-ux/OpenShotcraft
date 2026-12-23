import copy
import json
import tempfile
import unittest
from pathlib import Path
from openshotcraft.core import validate,samples,ease,PlanError
from openshotcraft.__main__ import main

DATA=json.loads((Path(__file__).parent.parent/"examples"/"reveal.json").read_text())
class PlanTests(unittest.TestCase):
    def test_exact_ranges_and_samples(self):
        p=validate(DATA); s=list(samples(p))
        self.assertEqual(p["total_frames"],144)
        self.assertEqual([x["frame"] for x in s],list(range(1,145)))
        self.assertEqual(s[0]["position"],DATA["shots"][0]["start"]["position"])
        self.assertEqual(s[71]["position"],DATA["shots"][0]["end"]["position"])
        self.assertEqual(s[72]["shot"],"detail")
        self.assertEqual(s[72]["position"],s[-1]["position"])
    def test_ease_endpoints(self):
        for k in ["linear","smoothstep","smootherstep"]:
            self.assertEqual(ease(0,k),0); self.assertEqual(ease(1,k),1)
            self.assertTrue(all(ease(i/100,k)<=ease((i+1)/100,k) for i in range(100)))
    def test_duplicate_ids(self):
        d=copy.deepcopy(DATA);d["shots"][1]["id"]=d["shots"][0]["id"]
        with self.assertRaises(PlanError): validate(d)
    def test_bad_number(self):
        d=copy.deepcopy(DATA);d["fps"]=True
        with self.assertRaises(PlanError): validate(d)
    def test_coincident_camera_crossing(self):
        d=copy.deepcopy(DATA);d["shots"][0]["start"]["position"]=[-1,0,0]
        d["shots"][0]["end"]["position"]=[1,0,0]
        d["shots"][0]["start"]["target"]=d["shots"][0]["end"]["target"]=[0,0,0]
        with self.assertRaises(PlanError): validate(d)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"compiled.json"
            self.assertEqual(main(["compile",str(Path(__file__).parent.parent/"examples"/"reveal.json"),str(path)]),0)
            before=path.read_bytes()
            self.assertEqual(main(["compile",str(Path(__file__).parent.parent/"examples"/"reveal.json"),str(path)]),2)
            self.assertEqual(path.read_bytes(),before)
if __name__=="__main__":
    unittest.main()
