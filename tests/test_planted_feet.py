import unittest
from math import sin,pi
from video_engine.planted_feet import planted_feet
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPair,DuelPattern,RootBeat,duel_contacts
from video_engine.anime_duel import duel_frame
class PlantedFeetTests(unittest.TestCase):
    def test_plant_and_swing(self):
        root=lambda t:10*sin(pi*t)
        for t in (.1,.3,.5,.8):
            for direction in (-1,1):
                dx,dy=planted_feet(t,root,direction=direction)["left"]
                self.assertAlmostEqual(root(t)+direction*dx,0);self.assertEqual(dy,0)
        self.assertAlmostEqual(planted_feet(1.5,root)["left"][1],-10)
        self.assertEqual(planted_feet(0,root)["left"],planted_feet(2,root)["left"])
        self.assertEqual(planted_feet(.5,lambda t:100*sin(pi*t))["left"][0],-32)
    def test_render_and_contact(self):
        p=DuelPattern((Beat(0,25,0,1),Beat(.75,65,.3,0),Beat(2,25,0,1)))
        roots=(RootBeat(0,0,0),RootBeat(1,15,-15),RootBeat(2,0,0))
        a=DuelPair(p,p,roots);b=DuelPair(p,p,roots,True)
        self.assertEqual(duel_contacts(320,180,True,style=a),duel_contacts(320,180,True,style=b))
        self.assertNotEqual(duel_frame(.65,160,90,ik=True,contact_vfx=True,style=a).tobytes(),duel_frame(.65,160,90,ik=True,contact_vfx=True,style=b).tobytes())
