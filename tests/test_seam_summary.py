import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine import decoded_quality as q
class SeamSummary(unittest.TestCase):
    def test_summary_and_exact_skip(self):
        values=[0,0,255,255,255];frames=[Image.new("RGB",(4,4),(v,v,v)) for v in values]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in frames)),patch.object(q,"rgb_difference",wraps=q.rgb_difference) as diff:
            legacy=q.inspect_clip_seams("x",[1,2,3,4]);self.assertEqual(diff.call_count,4)
            diff.reset_mock();r=q.inspect_clip_seams("x",[1,2,3,4],exact_prefilter=True,include_summary=True)
            self.assertEqual(diff.call_count,1);self.assertEqual(r["seams"],legacy["seams"])
            self.assertEqual(r["summary"],dict(limit=.08,failed_seams=1,worst_frame=2,worst_change=1.))
            self.assertFalse(r["passed"])
    def test_invalid_setting(self):
        with self.assertRaisesRegex(ValueError,"options"):q.inspect_clip_seams("x",[],include_summary=1)
