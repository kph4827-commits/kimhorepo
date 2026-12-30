import unittest
from PIL import Image
from video_engine.impact_vfx import Impact, impact_overlay
from video_engine.footwork import footwork
from video_engine.anime_duel import duel_frame

class ImpactTests(unittest.TestCase):
    def test_time_window_and_determinism(self):
        base=Image.new("RGBA",(120,90),"black")
        event=Impact(1,60,45,30,.5,seed=9)
        self.assertEqual(impact_overlay(base,.9,[event]).tobytes(),base.tobytes())
        a=impact_overlay(base,1.1,[event])
        self.assertNotEqual(a.tobytes(),base.tobytes())
        self.assertEqual(a.tobytes(),impact_overlay(base,1.1,[event]).tobytes())
        self.assertEqual(impact_overlay(base,1.5,[event]).tobytes(),base.tobytes())
    def test_fighter_integration(self):
        self.assertEqual(set(footwork(.1)),{"left","right","body"})
        base=duel_frame(.5,160,90)
        a=impact_overlay(base,.5,[Impact(.4,80,45,25)])
        self.assertEqual(a.size,(160,90))
        self.assertNotEqual(a.tobytes(),base.convert("RGBA").tobytes())
    def test_bad_values(self):
        with self.assertRaises(ValueError): Impact(0,0,0,duration=0)
        with self.assertRaises(ValueError): Impact(0,float("nan"),0)

    def test_roi_matches_full_frame_and_reduces_layer_area(self):
        from unittest.mock import patch
        from video_engine import impact_vfx as v
        base=Image.new("RGBA",(640,360),(25,80,150,180))
        events=[Impact(.1,320.25,160.75,22,.5,seed=17),Impact(.1,320,165,25,.5,seed=8),Impact(.1,2,2,20,.5)]
        roi=v._impact_roi(events[0],base.size)
        self.assertLess((roi[2]-roi[0])*(roi[3]-roi[1]),640*360//10)
        for t in (.1,.23,.35,.59,.6):
            actual=impact_overlay(base,t,events)
            with patch.object(v,"_impact_roi",side_effect=lambda e,size:(0,0,*size)):
                full=impact_overlay(base,t,events)
            self.assertEqual(actual.tobytes(),full.tobytes())

    def test_bounded_spark_reuse_and_uncached_seed(self):
        from unittest.mock import patch
        from video_engine import impact_vfx as v
        base=Image.new("RGBA",(160,120),(12,35,80,170))
        event=Impact(.1,80,60,20,.6,seed=123,sparks=24)
        v._cached_spark_parameters.cache_clear()
        times=[.1,.15,.3,.5,.69]
        actual=[impact_overlay(base,t,[event]).tobytes() for t in times]
        info=v._cached_spark_parameters.cache_info()
        self.assertEqual((info.misses,info.hits),(1,4))
        with patch.object(v,"_cached_spark_parameters",side_effect=v._spark_parameters):
            self.assertEqual(actual,[impact_overlay(base,t,[event]).tobytes() for t in times])
        b=Impact(.1,80,60,20,.6,seed=bytearray(b"legacy"),sparks=24)
        self.assertEqual(impact_overlay(base,.2,[b]).tobytes(),impact_overlay(base,.2,[b]).tobytes())
        for i in range(100):v._cached_spark_parameters(i,1)
        self.assertEqual(v._cached_spark_parameters.cache_info().currsize,64)
        v._cached_spark_parameters.cache_clear()
