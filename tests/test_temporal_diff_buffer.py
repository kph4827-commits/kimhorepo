import unittest
from PIL import Image
import numpy as np
from video_engine.temporal_quality import TemporalAccumulator
class TemporalDiffBuffer(unittest.TestCase):
    def test_reuse_is_opt_in_and_exact(self):
        imgs=[Image.new("RGB",(4,4),(v,v,v)) for v in [0,30,100,120]]
        a=TemporalAccumulator();b=TemporalAccumulator(reuse_difference_buffer=True)
        old=[];new=[];copies=[]
        for im in imgs:
            x=a.add(im);y=b.add(im)
            if x is not None:
                old.append(x);new.append(y);copies.append(y.copy())
        self.assertEqual(len({id(x) for x in old}),3)
        self.assertEqual(len({id(x) for x in new}),1)
        for x,y in zip(old,copies):np.testing.assert_array_equal(x,y)
        self.assertEqual(a.report(),b.report())
