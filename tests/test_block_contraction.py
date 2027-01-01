import unittest
import numpy as np
from PIL import Image
from video_engine.structural_quality import block_luma_ssim
class BlockContraction(unittest.TestCase):
    def test_partial_edges_match_scalar(self):
        rng=np.random.default_rng(42);a=rng.integers(0,256,(13,19),dtype=np.uint8);b=rng.integers(0,256,(13,19),dtype=np.uint8)
        for block in (1,4,8,20):
            total=0.
            for y in range(0,13,block):
                for x in range(0,19,block):
                    u=a[y:y+block,x:x+block].astype(float);v=b[y:y+block,x:x+block].astype(float)
                    ma,mb=u.mean(),v.mean();da=u-ma;db=v-mb
                    total+=u.size*((2*ma*mb+6.5025)*(2*(da*db).mean()+58.5225))/((ma*ma+mb*mb+6.5025)*((da*da).mean()+(db*db).mean()+58.5225))
            self.assertAlmostEqual(block_luma_ssim(Image.fromarray(a),Image.fromarray(b),block),total/a.size,places=12)
    def test_identity(self):
        im=Image.new("RGB",(11,7),(180,30,10))
        self.assertEqual(block_luma_ssim(im,im),1.)
