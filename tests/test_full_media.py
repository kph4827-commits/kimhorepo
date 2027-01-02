import unittest
from unittest.mock import patch
from PIL import Image
from examples import sparring
from video_engine.storyboard import Shot,shot_at
from video_engine.interpolation import interpolate_flow
from video_engine.quality_gate import inspect_frames
from video_engine.camera import camera_view
from scripts.verify_mp4 import verify

class FullMedia(unittest.TestCase):
    def test_timeline(self):
        shots=[Shot("a",0.1),Shot("b",0.2),Shot("c",0.1)]
        self.assertEqual(shot_at(shots,0.3),(shots[2],0))
        self.assertEqual(shot_at(shots,0.4),(None,0))
    def test_bounds(self):
        frame=Image.new("RGB",(8,8))
        for t in (-1,1.1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):interpolate_flow(frame,frame,t)
        with self.assertRaises(ValueError):camera_view(frame,8,8,pan_y=float("nan"))
        with self.assertRaisesRegex(ValueError,"position 2"):inspect_frames([frame,Image.new("RGB",(0,1))])
    def test_files(self):
        with patch("sys.argv",["sparring","out.gif","--fps","1","--seconds","1"]),patch("sys.stderr"):
            with self.assertRaises(SystemExit):sparring.main()
        with patch("subprocess.check_output",return_value=b'{"streams":[{"codec_type":"video"}]}'):
            with self.assertRaisesRegex(ValueError,"오디오"):verify("input.mp4")
