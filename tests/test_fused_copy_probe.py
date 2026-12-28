import json,unittest
from unittest.mock import patch
from fractions import Fraction
from video_engine.clip_assembly import _probe
class FusedCopyProbe(unittest.TestCase):
    def test_one_probe_checks_format_and_timing(self):
        meta={"streams":[{"codec_name":"h264","width":32,"height":32,"pix_fmt":"yuv420p","avg_frame_rate":"24/1","nb_read_frames":"2"}],"frames":[{"best_effort_timestamp_time":t} for t in ("0","0.041667")]}
        with patch("video_engine.clip_assembly.subprocess.check_output",return_value=json.dumps(meta)) as call:
            self.assertEqual(_probe("x",10,cadence=(24,2)),("h264",32,32,"yuv420p",Fraction(24),2))
            self.assertEqual(call.call_count,1)
        meta["frames"][1]["best_effort_timestamp_time"]="0.01"
        with patch("video_engine.clip_assembly.subprocess.check_output",return_value=json.dumps(meta)):
            with self.assertRaisesRegex(ValueError,"cadence"):_probe("x",10,cadence=(24,2))
