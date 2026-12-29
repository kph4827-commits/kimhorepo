import unittest,copy
from unittest.mock import patch
from video_engine.arm_ik3d import insert_motion_holds
class HoldFastCopy(unittest.TestCase):
    def test_independent_clones_and_budget(self):
        p=dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[1,1,0],clamped=False)
        c=dict(schema_version=1,fps=24,poses=[p,p])
        with patch("copy.deepcopy",wraps=copy.deepcopy) as dc:
            r=insert_motion_holds(c,{0:3},max_frames=5)
            self.assertEqual(dc.call_count,2)
        self.assertEqual(r["poses"],[p]*5)
        r["poses"][0]["hand"][0]=99
        self.assertEqual(r["poses"][1]["hand"],[1,1,0]);self.assertEqual(p["hand"],[1,1,0])
        with self.assertRaisesRegex(ValueError,"budget"):insert_motion_holds(c,{0:3},max_frames=4)
    def test_alias_fallback(self):
        j=[0,0,0];p=dict(shoulder=j,elbow=j,hand=[1,1,0],clamped=False)
        result=insert_motion_holds(dict(schema_version=1,poses=[p,p]),{0:1})
        self.assertIs(result["poses"][0]["shoulder"],result["poses"][0]["elbow"])
        self.assertIsNot(result["poses"][0]["shoulder"],j)
