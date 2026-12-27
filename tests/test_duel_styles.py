import unittest
from video_engine.duel_contact import duel_contacts,duel_layout,duel_styles
from video_engine.anime_duel import duel_frame
from video_engine.duel_movie import make_duel
from unittest.mock import patch

class DuelStylesTests(unittest.TestCase):
    def test_styles_contact_patterns(self):
        counts={}
        for style in duel_styles():
            hits=duel_contacts(640,360,True,style=style)
            counts[style]=len(hits)
            self.assertTrue(hits)
            self.assertTrue(all(0<=e.phase<2 for e in hits))
            self.assertEqual(duel_frame(hits[0].phase,160,90,ik=True,contact_vfx=True,style=style).size,(160,90))
        self.assertGreater(counts["quick"],counts["classic"])
        self.assertGreater(duel_contacts(640,360,True,style="charged")[0].phase,
                           duel_contacts(640,360,True)[0].phase)
    def test_bad_style(self):
        with self.assertRaises(ValueError):duel_layout(0,640,360,style="invalid")
        with self.assertRaises(ValueError):duel_frame(0,160,90,style="quick")
    def test_audio_same_style(self):
        expected=[e.phase for e in duel_contacts(1280,720,True,style="quick") if e.phase<1]
        with patch("video_engine.duel_movie.encode_mp4",return_value=24),patch("video_engine.duel_movie.write_impacts") as audio,patch("video_engine.duel_movie.mux_audio"):
            make_duel("unused",seconds=1,ik=True,contact_vfx=True,style="quick")
        self.assertEqual(audio.call_args.args[1],expected)
