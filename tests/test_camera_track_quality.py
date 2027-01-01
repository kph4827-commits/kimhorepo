import unittest
from PIL import Image
from video_engine.camera_track import CameraKey,CameraTrack
from video_engine.temporal_quality import temporal_report,temporal_gate

class CameraQualityTests(unittest.TestCase):
    def test_track(self):
        a,b=CameraKey(0,1,0,0),CameraKey(2,2,1,1)
        track=CameraTrack([a,b])
        self.assertEqual(track.sample(1),CameraKey(1,1.5,.5,.5))
        self.assertEqual(track.sample(4),b)
        image=Image.new("RGB",(64,32),"red")
        self.assertEqual(track.render(image,16,16,1).size,(16,16))
    def test_invalid(self):
        with self.assertRaises(ValueError): CameraKey(0,.5)
        with self.assertRaises(ValueError): CameraKey(0,1,1.1)
        with self.assertRaises(ValueError): CameraTrack([CameraKey(0),CameraKey(0)])
        with self.assertRaises(ValueError): CameraTrack([CameraKey(0)]).sample(float("nan"))
    def test_gate(self):
        def image(v):return Image.new("RGB",(8,8),(v,v,v))
        r=temporal_report([image(0)]*4)
        self.assertEqual(temporal_gate(r,max_static_pairs=2)["reasons"],("long_static_run","high_static_fraction"))
        self.assertTrue(temporal_gate(temporal_report([image(0),image(12),image(24)]))["passed"])
        self.assertFalse(temporal_gate(temporal_report([image(0),image(255)]))["passed"])
