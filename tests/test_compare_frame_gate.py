import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4,rgb_difference
class FrameGate(unittest.TestCase):
    def test_single_buffer_and_worst_gate(self):
        refs=[Image.new("RGB",(4,4),(0,0,0)) for _ in range(3)]
        actual=[Image.new("RGB",(4,4),(x,x,x)) for x in (0,60,0)]
        buffers=[]
        def diff(*a,**kw):
            r=rgb_difference(*a,**kw);buffers.append(r);return r
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("test.mp4"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)),patch("video_engine.decoded_quality.rgb_difference",side_effect=diff):
            r=compare_mp4("test.mp4",refs,max_mean_mae=20,max_frame_mae=59)
        self.assertEqual(len({id(x) for x in buffers}),1)
        self.assertEqual((r["mae"],r["worst_frame_mae"],r["worst_mae_frame"]),(20,60,1))
        self.assertTrue(r["mean_mae_passed"]);self.assertFalse(r["frame_mae_passed"]);self.assertFalse(r["passed"])
        with self.assertRaises(ValueError):compare_mp4("test.mp4",refs,max_frame_mae=float("nan"))
