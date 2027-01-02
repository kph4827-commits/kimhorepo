import unittest
import numpy as np
from PIL import Image
from video_engine.blender_smoke import _bilateral_denoise_image
class ChannelLUTTests(unittest.TestCase):
    def test_color_channels_and_stripe_edges(self):
        # Compare generic-axis baseline including disparate RGB channels.
        a=np.random.default_rng(123).integers(0,256,(83,59,3),dtype=np.uint8)
        x=a.astype(np.float32);h,w=x.shape[:2];p=np.pad(x,((1,1),(1,1),(0,0)),mode="edge")
        for sigma in (4,35,80):
            table=np.exp(-(np.arange(256,dtype=np.float32)**2)/(2*float(sigma)**2))
            accum=x.copy();weights=np.ones((h,w),np.float32)
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if not (dy or dx):continue
                    n=p[1+dy:h+1+dy,1+dx:w+1+dx]
                    delta=np.max(np.abs(n-x),axis=2).astype(np.uint8)
                    f=(table*(.5 if dy==0 or dx==0 else .25))[delta]
                    weights+=f;accum+=n*f[...,None]
            expected=np.rint(accum/weights[...,None]).clip(0,255).astype(np.uint8)
            self.assertTrue(np.array_equal(expected,np.asarray(_bilateral_denoise_image(Image.fromarray(a),sigma,stripe_rows=16))))
