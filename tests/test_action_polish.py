import unittest
from PIL import Image
from video_engine.impact_timing import hit_stop,impact_envelope
from video_engine.spotlight import spotlight
from video_engine.transition_curve import transition_weight

class ActionPolishTests(unittest.TestCase):
    def test_hit(self):
        self.assertAlmostEqual(hit_stop(1.03,[1]),1)
        self.assertAlmostEqual(hit_stop(2,[1]),1.935)
        self.assertEqual(impact_envelope(1,1),1)
    def test_light(self):
        a=Image.new("RGBA",(9,9),(0,0,0,123))
        b=spotlight(a,(4,4),3)
        self.assertGreater(b.getpixel((4,4))[0],0)
        self.assertEqual(b.getpixel((0,0)),a.getpixel((0,0)))
        self.assertEqual(b.getpixel((4,4))[3],123)
    def test_transition(self):
        self.assertEqual(transition_weight(0,1,2),0)
        self.assertEqual(transition_weight(2,1,2),.5)
        self.assertEqual(transition_weight(3,1,2),1)
