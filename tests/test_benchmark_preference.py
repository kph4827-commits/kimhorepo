import unittest
from video_engine.benchmark_ranking import filter_benchmark_candidates

def profile(crf, size, mse, reliable=True):
    return dict(crf=crf,preset="fast",sum_median_bytes=size,pixel_weighted_mse=mse,
                timing_reliable=reliable,timing_band_seconds=[1,2] if reliable else None,dominated_by=[])

class PreferenceTests(unittest.TestCase):
    def test_preferences(self):
        r={"profiles":[profile(18,200,1),profile(28,100,2)]}
        for preference,expected in [("lowest_bytes",28),("lowest_mse",18)]:
            q=filter_benchmark_candidates(r,max_total_bytes=250,preference=preference)
            self.assertEqual(q["preferred_recommendation"]["crf"],expected)
            self.assertIsNone(q["unique_recommendation"])
    def test_tie_and_pending(self):
        r={"profiles":[profile(18,100,1),profile(28,100,2)]}
        q=filter_benchmark_candidates(r,max_total_bytes=250,preference="lowest_bytes")
        self.assertEqual(q["preference_status"],"tie");self.assertIsNone(q["preferred_recommendation"])
        r["profiles"].append(profile(35,50,3,False))
        q=filter_benchmark_candidates(r,max_total_bytes=250,preference="lowest_bytes")
        self.assertEqual(q["preference_status"],"inconclusive");self.assertIsNone(q["preferred_recommendation"])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            filter_benchmark_candidates({"profiles":[]},max_total_bytes=1,preference="faster")
