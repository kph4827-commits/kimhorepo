import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import inspect_clip_seams
class SeamPrefix(unittest.TestCase):
    def test_early_stop_and_close(self):
        reads=[];closed=[]
        def decode(*a):
            try:
                for i in range(10):
                    reads.append(i);yield Image.new("RGB",(4,4),(i,i,i))
            finally:closed.append(True)
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=decode):
            full=inspect_clip_seams("x",[2,3]);self.assertEqual(len(reads),10)
            reads.clear();prefix=inspect_clip_seams("x",[2,3],stop_after_last_boundary=True,max_frames=4)
            self.assertEqual((len(reads),prefix["frames_examined"]),(4,4))
            self.assertEqual(full["seams"],prefix["seams"]);self.assertFalse(prefix["complete_scan"]);self.assertNotIn("frames",prefix);self.assertEqual(len(closed),2)
            with self.assertRaisesRegex(ValueError,"outside decoded"):inspect_clip_seams("x",[11],stop_after_last_boundary=True)
    def test_invalid_empty(self):
        with self.assertRaisesRegex(ValueError,"prefix policy"):inspect_clip_seams("x",[],stop_after_last_boundary=True)
