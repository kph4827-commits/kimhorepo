import unittest
from unittest.mock import patch
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,DuelPair,RootBeat,duel_roots,duel_contacts,fist_pair_at
from video_engine.anime_duel import duel_frame
class RootMotionTests(unittest.TestCase):
    def pair(self,beats=()):
        p=DuelPattern((Beat(0,25,0,1),Beat(.75,66,.3,0),Beat(2,25,0,1)))
        return DuelPair(p,p,beats)
    def test_scale_loop_and_spacing(self):
        p=self.pair((RootBeat(0,0,0),RootBeat(.75,60,-60),RootBeat(2,0,0)))
        self.assertEqual(duel_roots(0,640,360,style=p),duel_roots(2,640,360,style=p))
        for i in range(101):
            t=i/50;x,y=duel_roots(t,640,360,style=p)
            self.assertGreaterEqual(y-x,52-1e-8);self.assertGreaterEqual(x,32);self.assertLessEqual(y,608)
            self.assertEqual((2*x,2*y),duel_roots(t,1280,720,style=p))
        self.assertNotEqual(duel_roots(.5,640,360,style=p),duel_roots(.5,640,360,style=self.pair()))
    def test_shared_positions(self):
        p=self.pair((RootBeat(0,0,0),RootBeat(.75,-20,35),RootBeat(2,0,0)))
        x,y=duel_roots(.75,320,180,style=p)
        with patch("video_engine.duel_contact.fighter_fist_center",side_effect=lambda x,y,*args,**kw:(x,y)) as f:
            a,b,_=fist_pair_at(.75,320,180,style=p);self.assertEqual((a[0],b[0]),(x,y))
        self.assertEqual(duel_frame(.75,160,90,ik=True,contact_vfx=True,style=p).size,(160,90))
    def test_bad_loop(self):
        with self.assertRaises(ValueError):self.pair((RootBeat(0,0,0),RootBeat(2,1,0)))
