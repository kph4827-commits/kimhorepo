import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.effects import vignette,vignette_tiled
from video_engine.project import make_movie

class TiledVignetteTests(unittest.TestCase):
    def test_pixel_equivalence_and_alpha(self):
        rng=np.random.default_rng(54)
        for w,h in [(1,1),(1,7),(17,9),(64,48)]:
            a=rng.integers(0,256,size=(h,w,4),dtype=np.uint8)
            frame=Image.fromarray(a)
            for strength in (0,.35,1):
                for rows in (1,4,100):
                    out=np.asarray(vignette_tiled(frame,strength,rows))
                    np.testing.assert_array_equal(out,np.asarray(vignette(frame,strength)))
                    np.testing.assert_array_equal(out[:,:,3],a[:,:,3])
    def test_bad_options(self):
        f=Image.new("RGBA",(2,2))
        with self.assertRaises(ValueError):vignette_tiled(f,tile_rows=0)
        with self.assertRaises(ValueError):vignette_tiled(f,strength=float("nan"))
    def test_project_equivalence(self):
        image=Image.new("RGB",(20,16),"orange")
        with patch("video_engine.project.encode_mp4",side_effect=lambda frames,*args:list(frames)):
            kwargs=dict(width=32,height=16,fps=4,seconds=1,transition=0,budgeted=True)
            self.assertEqual(make_movie([image],"unused",**kwargs),
                             make_movie([image],"unused",tile_rows=3,**kwargs))
