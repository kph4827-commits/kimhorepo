import unittest
from video_engine.clip_assembly import _check_copy_cadence
class CadenceEarlyExit(unittest.TestCase):
    def test_early_rejection_and_shifted_origin(self):
        valid={"frames":[{"best_effort_timestamp_time":t} for t in ["2","2.041667","2.083333"]]}
        _check_copy_cadence(valid,24,3)
        invalid={"frames":[{"best_effort_timestamp_time":t} for t in ["0","0.01","not-a-timestamp"]]}
        with self.assertRaisesRegex(ValueError,"cadence mismatch"):_check_copy_cadence(invalid,24,3)
        with self.assertRaisesRegex(ValueError,"cadence mismatch"):_check_copy_cadence(valid,24,2)
