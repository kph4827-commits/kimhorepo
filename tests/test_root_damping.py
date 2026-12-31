import unittest
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,DuelPair,RootBeat,duel_roots,duel_contacts
from video_engine.planted_feet import stance_motion_report
class RootDampingTests(unittest.TestCase):
    def pair(self,d):
        a=DuelPattern((Beat(0,25,0,1),Beat(.4,20,-.5,1),Beat(.85,64,.7,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
        b=DuelPattern((Beat(0,25,0,1),Beat(.4,20,.1,1),Beat(.92,61,.4,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
        return DuelPair(a,b,(RootBeat(0,0,0),RootBeat(.45,-18,24),RootBeat(.85,32,-20),RootBeat(1.4,-25,-5),RootBeat(2,0,0)),True,d)
    def test_travel_reduced(self):
        a,b=self.pair(0),self.pair(.65)
        def travel(s):return sum(r["travel_px"] for r in stance_motion_report(s,1280,720,samples_per_second=24)["feet"].values())
        self.assertLess(travel(b),travel(a)*.3)
        self.assertEqual(len(duel_contacts(1280,720,True,style=b)),2)
    def test_loop_spacing(self):
        p=self.pair(.8)
        self.assertEqual(duel_roots(0,640,360,style=p),duel_roots(2,640,360,style=p))
        for i in range(49):
            x,y=duel_roots(i/24,640,360,style=p);self.assertGreaterEqual(y-x,52-1e-8)
        with self.assertRaises(ValueError):self.pair(.9)
