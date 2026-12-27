import unittest
from video_engine.duel_contact import swept_circle_contact,first_swept_contact,first_contact
from video_engine.anime_duel import duel_frame

class SweptContactTests(unittest.TestCase):
    def test_tunnelling(self):
        # Endpoints do not overlap, but paths cross.
        self.assertAlmostEqual(swept_circle_contact((-10,0),(10,0),(10,0),(-10,0),2),.45)
        self.assertIsNone(swept_circle_contact((-10,10),(10,0),(10,10),(-10,0),2))
    def test_initial_and_stationary(self):
        self.assertEqual(swept_circle_contact((0,0),(1,0),(0,0),(1,0),2),0)
        self.assertIsNone(swept_circle_contact((0,0),(3,0),(0,0),(3,0),2))
        with self.assertRaises(ValueError):swept_circle_contact((0,0),(0,0),(0,0),(0,0),0)
    def test_real_sample(self):
        a=first_swept_contact(640,360,True);b=first_contact(640,360,True)
        self.assertIsNotNone(a);self.assertIsNotNone(b)
        self.assertLessEqual(a.phase,b.phase)
        self.assertLessEqual(b.phase-a.phase,1/120+1e-8)
        self.assertEqual(duel_frame(a.phase+.1,320,180,ik=True,contact_vfx=True).size,(320,180))
