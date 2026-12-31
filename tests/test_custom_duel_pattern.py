import unittest
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,duel_contacts,duel_layout
from video_engine.anime_duel import duel_frame
from video_engine.duel_movie import make_duel
from unittest.mock import patch

class CustomPatternTests(unittest.TestCase):
    def pattern(self):
        return DuelPattern((Beat(0,25,0,1),Beat(.4,20,0,1),Beat(.85,64,0,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
    def test_custom_loop_and_events(self):
        p=self.pattern();r=duel_contacts(640,360,True,style=p)
        self.assertTrue(r)
        self.assertEqual(duel_layout(0,640,360,style=p),duel_layout(2,640,360,style=p))
        self.assertEqual(duel_frame(.85,160,90,ik=True,contact_vfx=True,style=p).size,(160,90))
    def test_reject_bad_patterns(self):
        for beats in ([Beat(0,25,0,1),Beat(1,25,0,1)],
            [Beat(0,25,0,1),Beat(2,65,0,1)],
            [Beat(0,25,0,1),Beat(1,90,0,0),Beat(2,25,0,1)]):
            with self.assertRaises(ValueError):DuelPattern(tuple(beats))
    def test_audio_uses_custom_events(self):
        p=self.pattern();expected=[x.phase for x in duel_contacts(1280,720,True,style=p) if x.phase<1]
        with patch("video_engine.duel_movie.encode_mp4",return_value=24),patch("video_engine.duel_movie.write_impacts") as audio,patch("video_engine.duel_movie.mux_audio"):
            make_duel("unused",seconds=1,ik=True,contact_vfx=True,style=p)
        self.assertEqual(audio.call_args.args[1],expected)
