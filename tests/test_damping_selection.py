import unittest
import test_root_damping
from video_engine.planted_feet import choose_root_damping
class DampingSelectionTests(unittest.TestCase):
    def test_select_minimum_eligible(self):
        style=test_root_damping.RootDampingTests().pair(0)
        chosen,r=choose_root_damping(style,1280,720,target_reduction=.75,max_contact_shift=.12,candidates=(.8,.65,.5,0))
        self.assertTrue(r["target_met"]);self.assertEqual(chosen.root_damping,.65)
        self.assertGreaterEqual(r["selected"]["reduction"],.75);self.assertTrue(all(not row["eligible"] for row in r["trials"][:-1]))
    def test_impossible_returns_baseline(self):
        style=test_root_damping.RootDampingTests().pair(.8)
        chosen,r=choose_root_damping(style,1280,720,target_reduction=1,max_contact_shift=0,candidates=(0,.8))
        self.assertFalse(r["target_met"]);self.assertEqual(chosen.root_damping,0)
