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

    def test_static_span_earliest_tie_and_cut_reset(self):
        r=temporal_report((solid(v) for v in [0,0,0,255,255,255,245]),include_static_span=True)
        self.assertEqual(r["longest_static_span"],(0,2))
        self.assertIsNone(temporal_report([solid(0),solid(255)],include_static_span=True)["longest_static_span"])
        self.assertNotIn("longest_static_span",temporal_report([solid(0),solid(0)]))
        with self.assertRaises(ValueError):temporal_report([solid(0)]*2,include_static_span=1)

    def test_report_reuses_difference_and_matches_baseline(self):
        from unittest.mock import patch
        from video_engine import temporal_quality as q
        frames=[solid(v) for v in [0,3,9,255,255,240]]
        plain=q.TemporalAccumulator()
        for frame in frames:plain.add(frame)
        buffers=[]
        orig=q.rgb_difference
        def observe(current,previous,*,out=None):
            buffers.append(out);return orig(current,previous,out=out)
        with patch.object(q,"rgb_difference",side_effect=observe):
            self.assertEqual(q.temporal_report(frames),plain.report())
        self.assertEqual(len(buffers),5)
        self.assertTrue(all(b is buffers[0] and b is not None for b in buffers))

    def test_bounded_multiple_static_runs_and_repeated_report(self):
        from video_engine.temporal_quality import TemporalAccumulator
        a=TemporalAccumulator(static_span_limit=2)
        for v in [0,0,255,255,128,128,128]:a.add(solid(v))
        r=a.report(include_static_span=True)
        self.assertEqual(r["static_spans"],[(0,1),(2,3)])
        self.assertEqual(r["static_span_count"],3)
        self.assertTrue(r["static_spans_truncated"])
        self.assertEqual(r["longest_static_span"],(4,6))
        self.assertEqual(a.report(include_static_span=True),r)
        a.add(solid(90))
        self.assertEqual(a.report()["static_span_count"],3)
        b=temporal_report([solid(v) for v in [10,20,20,30,30]],static_span_limit=4)
        self.assertEqual(b["static_spans"],[(1,2),(3,4)])
        self.assertFalse(b["static_spans_truncated"])
        self.assertNotIn("static_spans",temporal_report([solid(1),solid(1)]))
        with self.assertRaises(ValueError):TemporalAccumulator(static_span_limit=0)
