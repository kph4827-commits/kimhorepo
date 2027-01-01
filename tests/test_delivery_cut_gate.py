import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import validate_render_delivery
class DeliveryCutGateTests(unittest.TestCase):
    def test_cut_candidates_in_single_decode(self):
        a=Image.new("RGB",(16,16),(40,40,40));b=Image.new("RGB",(16,16),(200,200,200));c=Image.new("RGB",(16,16),(210,210,210))
        args=dict(width=16,height=16,frames=3,fps=24,max_flicker_candidates=3)
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in (a,b,c))) as decode,patch("video_engine.decoded_quality.inspect_frame_timing",return_value={"passed":True}):
            r=validate_render_delivery("x",**args,max_candidate_cut_fraction=.49)
            self.assertEqual(r["reasons"],["candidate_cut_fraction"])
            self.assertEqual(r["inspection"]["quality"]["candidate_cuts"],1)
            self.assertEqual(decode.call_count,1)
            self.assertTrue(validate_render_delivery("x",**args,max_candidate_cut_fraction=.5)["passed"])
    def test_invalid_limit_preflight(self):
        with patch("video_engine.decoded_quality.inspect_mp4",side_effect=AssertionError("decoded invalid request")):
            for v in (True,-.01,1.01,float("nan"),"0.1"):
                with self.assertRaisesRegex(ValueError,"cut fraction"):
                    validate_render_delivery("x",width=16,height=16,frames=3,fps=24,max_candidate_cut_fraction=v)
