import unittest
import numpy as np
from video_engine.temporal_quality import LuminanceAccumulator
class LuminanceBufferReuse(unittest.TestCase):
    def test_buffers_reused_and_level_exact(self):
        rng=np.random.default_rng(45);a=LuminanceAccumulator()
        for i in range(10):
            rgb=rng.integers(0,256,(13,17,3),dtype=np.uint8);a.add_rgb(rgb)
            if i==0:buffers=(a._weighted,a._scratch)
            self.assertIs(a._weighted,buffers[0]);self.assertIs(a._scratch,buffers[1])
            f=rgb.astype(np.float32);self.assertEqual(a.previous,float(np.mean(f[:,:,0]*.2126+f[:,:,1]*.7152+f[:,:,2]*.0722)/255))
        self.assertEqual(a.report()["frames"],10)
