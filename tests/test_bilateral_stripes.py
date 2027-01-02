import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.blender_smoke import _bilateral_denoise_image,render_blender_motion_smoke
class BilateralStripes(unittest.TestCase):
    def test_stripe_size_does_not_change_pixels(self):
        a=np.random.default_rng(42).integers(0,256,(79,33,4),dtype=np.uint8);im=Image.fromarray(a)
        ref=_bilateral_denoise_image(im,35,stripe_rows=64)
        for n in (1,7,16,256):
            self.assertEqual(ref.tobytes(),_bilateral_denoise_image(im,35,stripe_rows=n).tobytes())
        self.assertEqual(ref.getchannel("A").tobytes(),im.getchannel("A").tobytes())
    def test_lut_matches_original_formula(self):
        a=np.random.default_rng(99).integers(0,256,(67,41,3),dtype=np.uint8)
        rgb=a.astype(np.float32);h,w=rgb.shape[:2];pad=np.pad(rgb,((1,1),(1,1),(0,0)),mode="edge")
        for sigma in (1,8,35,80):
            acc=rgb.copy();weights=np.ones((h,w),np.float32)
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if not (dx or dy):continue
                    neighbor=pad[1+dy:h+1+dy,1+dx:w+1+dx]
                    delta=np.max(np.abs(neighbor-rgb),axis=2)
                    k=(.5 if dy==0 or dx==0 else .25)*np.exp(-(delta*delta)/(2*float(sigma)**2))
                    weights+=k;acc+=neighbor*k[...,None]
            expected=np.rint(acc/weights[...,None]).clip(0,255).astype(np.uint8)
            self.assertTrue(np.array_equal(expected,np.asarray(_bilateral_denoise_image(Image.fromarray(a),sigma,stripe_rows=16))))
    def test_preflight_validation(self):
        with patch("shutil.which",side_effect=AssertionError("renderer started")):
            for v in (True,0,257,1.5):
                with self.assertRaisesRegex(ValueError,"stripe size"):render_blender_motion_smoke(bilateral_sigma=35,bilateral_stripe_rows=v)
            with self.assertRaisesRegex(ValueError,"stripe size"):render_blender_motion_smoke(bilateral_stripe_rows=16)
