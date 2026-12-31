import unittest
from PIL import Image
from video_engine.pose_fighter import front_arm,pose_fighter,fighter_fist_center
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,duel_pose_controls,duel_contacts
from video_engine.anime_duel import duel_frame

class PoseControlTests(unittest.TestCase):
    def test_controls_change_shared_geometry(self):
        a=front_arm(.2,40,True);b=front_arm(.2,40,True,lean=.5,guard=1)
        self.assertNotEqual(a,b)
        a=fighter_fist_center(100,150,.2,reach=40,ik=True)
        b=fighter_fist_center(100,150,.2,reach=40,ik=True,lean=.5,guard=1)
        self.assertGreater(b[0],a[0]);self.assertLess(b[1],a[1])
        im=Image.new("RGBA",(320,180));self.assertNotEqual(pose_fighter(im.copy(),100,150,.2).tobytes(),pose_fighter(im.copy(),100,150,.2,lean=.5,guard=1).tobytes())
    def test_custom_controls(self):
        p=DuelPattern((Beat(0,25,0,1),Beat(.4,20,-.5,1),Beat(.85,64,.7,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
        self.assertEqual(duel_pose_controls(.85,p),{"lean":.7,"guard":0.})
        self.assertTrue(duel_contacts(1280,720,True,style=p))
        self.assertEqual(duel_frame(.85,160,90,ik=True,contact_vfx=True,style=p).size,(160,90))
        with self.assertRaises(ValueError):front_arm(0,lean=2)
