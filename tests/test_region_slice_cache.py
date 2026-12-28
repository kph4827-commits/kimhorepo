import math,unittest
from unittest.mock import patch
import numpy as np
from video_engine.decoded_quality import RegionDifferenceAccumulator
class RegionSliceCache(unittest.TestCase):
    def test_slice_math_once_per_region(self):
        regions={"left":(0,0,.5,1),"right":(.5,0,1,1)}
        a=RegionDifferenceAccumulator(regions);a.add(None,(8,8))
        d=np.ones((8,8,3),dtype=np.int16)*255
        with patch.object(math,"floor",wraps=math.floor) as floor,patch.object(math,"ceil",wraps=math.ceil) as ceil:
            for _ in range(9):a.add(d,(8,8))
        self.assertEqual((floor.call_count,ceil.call_count),(4,4))
        self.assertEqual(a.report()["left"]["mean_change"],1.)
        with self.assertRaises(ValueError):a.add(d,(9,8))
