import unittest
from video_engine.duel_contact import Contact,duel_contacts
from video_engine.contact_camera import contact_camera_motion
from video_engine.anime_duel import duel_frame

class ContactCameraTests(unittest.TestCase):
    def test_entry_and_decay(self):
        contacts=(Contact(.6,10,10,1.),Contact(1.,10,10,.2))
        self.assertEqual(contact_camera_motion(.59,contacts),(0.,0.,0.))
        self.assertEqual(contact_camera_motion(.6,contacts),(1.,0.,0.))
        self.assertAlmostEqual(contact_camera_motion(1.,contacts)[0],.4)
        self.assertEqual(contact_camera_motion(1.26,contacts),(0.,0.,0.))
    def test_bounds(self):
        contacts=(Contact(.6,0,0,1.),)*12
        pulse,x,y=contact_camera_motion(.62,contacts,scale=2,max_pixels=5)
        self.assertLessEqual(pulse,1.)
        self.assertTrue(abs(x)<=10 and abs(y)<=10)
    def test_original_duel(self):
        events=duel_contacts(640,360,True)
        self.assertTrue(events)
        t=events[0].phase
        self.assertGreater(contact_camera_motion(t,events)[0],0)
        self.assertEqual(duel_frame(t,320,180,ik=True,contact_vfx=True).size,(320,180))
