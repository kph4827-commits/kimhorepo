import unittest
from PIL import Image
from video_engine.lighting import exposure,bloom
from video_engine.scene import TimedEffect,apply_effects
from video_engine.transitions import wipe
from video_engine.particles import particles

class ExtendedEffectsTests(unittest.TestCase):
    def test_lighting(self):
        im=Image.new("RGBA",(8,8),(50,60,70,123))
        self.assertEqual(exposure(im,1).getpixel((0,0)),(100,120,140,123))
        self.assertEqual(bloom(im).getpixel((0,0))[3],123)
    def test_scene(self):
        im=Image.new("RGBA",(8,8))
        effect=TimedEffect(0,2,lambda frame,p: Image.new("RGBA",frame.size,(int(p*100),0,0,255)))
        self.assertEqual(apply_effects(im,1,[effect]).getpixel((0,0)),(50,0,0,255))
    def test_wipe(self):
        a=Image.new("RGBA",(8,8),"black")
        b=Image.new("RGBA",(8,8),"white")
        self.assertEqual(wipe(a,b,1).tobytes(),b.tobytes())
    def test_particles(self):
        im=Image.new("RGBA",(8,8))
        self.assertEqual(particles(im,1).tobytes(),particles(im,1).tobytes())
