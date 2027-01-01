import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine import decoded_quality as q
class SeamContext(unittest.TestCase):
    def test_shared_context(self):
        imgs=[Image.new("RGB",(4,4),(i*10,i*10,i*10)) for i in range(8)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)),patch.object(q,"rgb_difference",wraps=q.rgb_difference) as diff:
            result=q.inspect_clip_seams("x",[2,4],context_pairs=1,stop_after_last_boundary=True)
            self.assertEqual(diff.call_count,5);self.assertEqual(result["frames_examined"],6)
            for seam in result["seams"]:
                self.assertAlmostEqual(seam["context_ratio"],1);self.assertEqual(seam["context_pairs"],2)
    def test_tail_context_and_policy(self):
        imgs=[Image.new("RGB",(4,4)) for _ in range(3)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)):
            r=q.inspect_clip_seams("x",[2],context_pairs=2,stop_after_last_boundary=True)
            self.assertEqual(r["seams"][0]["context_pairs"],1);self.assertIsNone(r["seams"][0]["context_ratio"])
        with self.assertRaises(ValueError):q.inspect_clip_seams("x",[2],context_pairs=9)
