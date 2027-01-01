import unittest
from unittest.mock import patch
from video_engine.decoded_quality import validate_render_delivery
class AudioDeliveryTests(unittest.TestCase):
    def test_opt_in_audio_boundary_gate(self):
        r={"width":32,"height":32,"codec":"h264","quality":{"frames":4},"timing":{"passed":True},"luminance":{"dark_fraction":0,"alternating_brightness_candidates":0},"av_alignment":{"passed":False}}
        with patch("video_engine.decoded_quality.inspect_mp4",return_value=r) as inspect:
            args=dict(width=32,height=32,frames=4,fps=24)
            self.assertTrue(validate_render_delivery("x",**args)["passed"])
            self.assertNotIn("av_tolerance_ms",inspect.call_args.kwargs)
            bad=validate_render_delivery("x",**args,av_tolerance_ms=25)
            self.assertEqual(bad["reasons"],["av_alignment"])
            self.assertEqual(inspect.call_args.kwargs["av_tolerance_ms"],25)
            self.assertTrue(inspect.call_args.kwargs["require_audio"])
            r["av_alignment"]["passed"]=True
            self.assertTrue(validate_render_delivery("x",**args,av_tolerance_ms=25)["passed"])
            for v in (True,-1,float("nan")):
                with self.assertRaises(ValueError):validate_render_delivery("x",**args,av_tolerance_ms=v)
