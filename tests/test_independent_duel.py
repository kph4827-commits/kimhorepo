import unittest
from unittest.mock import patch
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,DuelPair,duel_pose_states,duel_contacts
from video_engine.anime_duel import duel_frame
from video_engine.duel_movie import make_duel

class IndependentDuelTests(unittest.TestCase):
    def pair(self):
        a=DuelPattern((Beat(0,25,0,1),Beat(.4,20,-.5,1),Beat(.85,64,.7,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
        b=DuelPattern((Beat(0,25,0,1),Beat(.4,20,.1,1),Beat(.92,61,.4,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
        return DuelPair(a,b)
    def test_independent_states(self):
        p=self.pair();left,right=duel_pose_states(.85,p)
        self.assertNotEqual(left,right);self.assertEqual(left[0],64)
        self.assertTrue(duel_contacts(1280,720,True,style=p))
        self.assertEqual(duel_frame(.85,160,90,ik=True,contact_vfx=True,style=p).size,(160,90))
    def test_audio_uses_pair(self):
        p=self.pair();expected=[e.phase for e in duel_contacts(1280,720,True,style=p) if e.phase<1]
        with patch("video_engine.duel_movie.encode_mp4",return_value=24),patch("video_engine.duel_movie.write_impacts") as audio,patch("video_engine.duel_movie.mux_audio"):
            make_duel("unused",seconds=1,ik=True,contact_vfx=True,style=p)
        self.assertEqual(audio.call_args.args[1],expected)
