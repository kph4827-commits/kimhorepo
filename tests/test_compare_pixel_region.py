import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4,rgb_difference
class PixelRegion(unittest.TestCase):
    def test_region_only(self):
        ref=Image.new("RGB",(4,4),(0,0,0));actual=ref.copy();actual.paste((255,255,255),(0,0,2,2))
        shapes=[]
        def diff(*a,**kw):
            shapes.append(a[0].shape);return rgb_difference(*a,**kw)
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in [actual])),patch("video_engine.decoded_quality.rgb_difference",side_effect=diff):
            r=compare_mp4("x",[ref],region_px=(2,2,4,4),min_frame_psnr_db=100)
            s=compare_mp4("x",[ref],region_px=(0,0,2,2))
            with self.assertRaises(ValueError):compare_mp4("x",[ref],region_px=(0,0,5,4))
        self.assertTrue(r["passed"]);self.assertEqual((s["mae"],s["mse"]),(255,65025))
        self.assertEqual(shapes,[(2,2,3),(2,2,3)])

    def test_pair_budget_counts_only_metric_region(self):
        frames=[Image.new("RGB",(4,4),(i,i,i)) for i in range(3)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in frames)) as decode:
            with self.assertRaisesRegex(ValueError,"Compared RGB budget exceeded"):
                compare_mp4("x",frames,region_px=(0,0,2,2),max_compared_rgb_bytes=23)
            decode.assert_not_called()
            with self.assertRaisesRegex(ValueError,"Compared RGB budget exceeded"):
                compare_mp4("x",frames,region_px=(0,0,2,2),max_compared_rgb_bytes=71)
            result=compare_mp4("x",frames,region_px=(0,0,2,2),max_compared_rgb_bytes=72)
            self.assertEqual(result["compared_rgb_bytes"],72)
            self.assertTrue(result["exact"])
