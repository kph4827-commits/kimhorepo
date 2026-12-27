import unittest
from PIL import Image
from video_engine.temporal_quality import temporal_report

def solid(v,size=(8,8)):
    return Image.new("RGB",size,(v,v,v))

class TemporalTests(unittest.TestCase):
    def test_cut_static_motion(self):
        r=temporal_report(solid(v) for v in [0,0,255,255,245,245,245])
        self.assertEqual(r["frames"],7)
        self.assertEqual(r["candidate_cuts"],1)
        self.assertEqual(r["static_pairs"],4)
        self.assertEqual(r["longest_static_pairs"],2)
        self.assertAlmostEqual(r["mean_noncut_change"],10/255/5)
    def test_all_cuts(self):
        r=temporal_report([solid(0),solid(255)])
        self.assertIsNone(r["mean_noncut_change"])
        self.assertIsNone(r["static_fraction"])
    def test_invalid(self):
        with self.assertRaises(ValueError): temporal_report([solid(0)])
        with self.assertRaises(ValueError): temporal_report([solid(0),solid(0,(9,8))])
        with self.assertRaises(ValueError): temporal_report([],static_threshold=.5)
