import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine import decoded_quality as q
class ExactPrefilter(unittest.TestCase):
    def test_output_and_calls(self):
        refs=[Image.new("RGB",(8,8)) for _ in range(4)]
        actual=[r.copy() for r in refs];actual[2].paste("white",(0,0,8,8))
        with patch.object(q,"_metadata",return_value=(Path("x"),8,8,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in actual)),patch.object(q,"rgb_difference",wraps=q.rgb_difference) as diff:
            opts=dict(structural=True,pixel_error_threshold=0,max_error_pixel_fraction=.25,min_exact_frame_fraction=.75)
            a=q.compare_mp4("x",refs,**opts);self.assertEqual(diff.call_count,4)
            diff.reset_mock();b=q.compare_mp4("x",refs,exact_prefilter=True,**opts)
            self.assertEqual(a,b);self.assertEqual(diff.call_count,1)
    def test_invalid_policy(self):
        with self.assertRaisesRegex(ValueError,"prefilter"):q.compare_mp4("x",[],exact_prefilter=1)
