import unittest
from video_engine.action_scene import sparring_frame

class SceneTests(unittest.TestCase):
    def test_frame(self):
        a=sparring_frame(0,320,180)
        b=sparring_frame(.65,320,180)
        self.assertEqual(a.size,(320,180))
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(a.tobytes(),sparring_frame(2,320,180).tobytes())
