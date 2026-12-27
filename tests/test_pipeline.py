import unittest
from video_engine.pipeline import render_frames
from video_engine.motion import sample_keyframes

class PipelineTests(unittest.TestCase):
    def test_render(self):
        frames = render_frames(lambda i,t: bytes([i])*16, 1, 4, 2, 2, 64)
        self.assertEqual(list(frames), [bytes([i])*16 for i in range(4)])

    def test_invalid_frame(self):
        with self.assertRaises(ValueError):
            list(render_frames(lambda i,t: b'', 1, 1, 2, 2, 64))

    def test_motion(self):
        self.assertEqual(sample_keyframes([(0,0),(2,10)],1),5)
