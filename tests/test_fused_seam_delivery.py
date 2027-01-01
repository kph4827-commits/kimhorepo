import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import validate_render_delivery,inspect_mp4
class FusedSeamDelivery(unittest.TestCase):
    def test_seams_in_one_decode_and_reject_large_change(self):
        frames=[Image.new("RGB",(16,16),(v,v,v)) for v in (80,85,110,115)]
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)) as d,patch("video_engine.decoded_quality.inspect_frame_timing",return_value={"passed":True}):
            r=validate_render_delivery("x",width=16,height=16,frames=4,fps=24,max_flicker_candidates=3,seam_boundaries=[2],max_seam_change=.05)
            self.assertEqual(r["reasons"],["seam_change"]);self.assertEqual(d.call_count,1)
            self.assertAlmostEqual(r["inspection"]["seams"]["measurements"][0]["change"],25/255)
            self.assertTrue(validate_render_delivery("x",width=16,height=16,frames=4,fps=24,max_flicker_candidates=3,seam_boundaries=[2],max_seam_change=.1)["passed"])
    def test_invalid_boundaries_before_decode(self):
        with patch("video_engine.decoded_quality._metadata",side_effect=AssertionError("probed invalid policy")):
            for b in ([0],[1,1],[True]):
                with self.assertRaisesRegex(ValueError,"seam boundaries"):inspect_mp4("x",seam_boundaries=b)
            with self.assertRaisesRegex(ValueError,"Seam frame limit"):inspect_mp4("x",seam_boundaries=[4],max_frames=4)
