import unittest
from video_engine.duel_contact import contact_at,first_contact
from video_engine.pose_fighter import fighter_fist_center
from video_engine.anime_duel import duel_frame
from video_engine.duel_movie import make_duel

class DuelContactTests(unittest.TestCase):
    def test_first_contact(self):
        c=first_contact(640,360,True)
        self.assertIsNotNone(c)
        self.assertIsNone(contact_at(0,640,360,True))
        self.assertEqual(c,contact_at(c.phase,640,360,True))
        self.assertTrue(0<c.phase<1)
    def test_direction_and_scaling(self):
        a=fighter_fist_center(100,100,.65,1,1,60,True)
        b=fighter_fist_center(100,100,.65,1,-1,60,True)
        self.assertGreater(a[0],b[0])
        self.assertAlmostEqual(a[1],b[1])
        c=first_contact(1280,720,True)
        self.assertIsNotNone(c)
        self.assertLess(abs(c.x/2-first_contact(640,360,True).x),3)
    def test_render_option(self):
        c=first_contact(320,180,True)
        t=c.phase+.1
        a=duel_frame(t,160,90,ik=True,contact_vfx=True)
        self.assertEqual(a.size,(160,90))
        self.assertEqual(a.tobytes(),duel_frame(t,160,90,ik=True,contact_vfx=True).tobytes())
        with self.assertRaises(ValueError):make_duel("unused",extra_impacts=True,contact_vfx=True)
