import unittest
from PIL import Image
from video_engine.decoded_quality import multi_region_motion_report,region_motion_report
class MultiRegionTests(unittest.TestCase):
    def test_equivalence(self):
        a=Image.new("RGB",(16,16),"black");b=a.copy();b.paste("white",(8,0,16,16))
        regions={"a":(0,0,.5,1),"b":(.5,0,1,1)}
        result=multi_region_motion_report(iter([a,b]),regions)
        for name,r in regions.items():self.assertEqual(result[name],region_motion_report([a,b],r))
    def test_invalid(self):
        with self.assertRaises(ValueError):multi_region_motion_report([], {})


    def test_actual_encoded_face_motion_and_static_background_gate(self):
        import tempfile,subprocess
        from pathlib import Path
        from unittest.mock import patch
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for i in range(4):
                im=Image.new("RGB",(64,64),"black")
                if i%2:im.paste("white",(32,16,64,48))
                im.save(p/f"f{i:02d}.png")
            video=p/"blink.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-i",str(p/"f%02d.png"),"-c:v","libx264","-crf","0","-pix_fmt","yuv420p",str(video)],check=True)
            regions={"background":(0,0,.5,1),"expression":(.5,.25,1,.75)}
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                r=q.inspect_multi_region_motion(video,regions,min_active_fraction={"expression":1},max_active_fraction={"background":0,"expression":1})
                self.assertEqual(decode.call_count,1)
            self.assertEqual(r["expression"]["active_pairs"],3)
            self.assertTrue(r["expression"]["active_fraction_passed"])
            self.assertEqual(r["background"]["active_pairs"],0)
            self.assertTrue(r["background"]["active_fraction_passed"])
            with self.assertRaisesRegex(ValueError,"Inverted"):
                q.multi_region_motion_report([],regions,min_active_fraction={"expression":1},max_active_fraction={"expression":0})

            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                delivery=q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,
                    max_dark_fraction=1,max_flicker_candidates=10,regions=regions,
                    min_region_active_fraction={"expression":.25},max_region_active_fraction={"background":0,"expression":.5})
                self.assertEqual(decode.call_count,1)
            self.assertEqual(delivery["reasons"],["region_excess_motion:expression"])
            with patch.object(q,"_decode_rgb") as decode:
                with self.assertRaisesRegex(ValueError,"Inverted"):
                    q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,
                        regions=regions,min_region_active_fraction={"expression":1},max_region_active_fraction={"expression":.5})
                decode.assert_not_called()

            # Same physical region can have separate thresholds for subtle
            # expression vs large changes while sharing its mean computation.
            both={"subtle":(.5,.25,1,.75),"coarse":(.5,.25,1,.75)}
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                result=q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,
                    max_dark_fraction=1,max_flicker_candidates=10,regions=both,
                    region_active_thresholds={"subtle":.01,"coarse":1},
                    min_region_active_fraction={"subtle":1},max_region_active_fraction={"coarse":0})
                self.assertEqual(decode.call_count,1)
            self.assertTrue(result["passed"])
            self.assertEqual(result["inspection"]["regions"]["subtle"]["active_pairs"],3)
            self.assertEqual(result["inspection"]["regions"]["coarse"]["active_pairs"],0)
            with patch.object(q,"_decode_rgb") as decode:
                with self.assertRaisesRegex(ValueError,"per-region"):
                    q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,regions=both,
                        region_active_thresholds={"unknown":.1})
                decode.assert_not_called()

    def test_low_amplitude_region_threshold_and_shared_bounds(self):
        from video_engine.decoded_quality import RegionDifferenceAccumulator
        import numpy as np
        regions={"fine":(0,0,1,1),"coarse":(0,0,1,1)}
        frames=[Image.new("RGB",(16,16),(100,100,100)),Image.new("RGB",(16,16),(102,102,102))]
        result=multi_region_motion_report(frames,regions,active_thresholds={"fine":.005,"coarse":.01})
        self.assertEqual((result["fine"]["active_pairs"],result["coarse"]["active_pairs"]),(1,0))
        acc=RegionDifferenceAccumulator(regions,active_thresholds={"fine":.005,"coarse":.01})
        acc.add(None,(16,16));acc.add(np.full((16,16,3),2,dtype=np.uint8),(16,16))
        self.assertEqual(len(acc.slices),1)
        self.assertEqual(acc.report(),result)

    def test_region_windows_exclude_scene_cut_and_share_decode(self):
        import tempfile,subprocess
        from pathlib import Path
        from unittest.mock import patch
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for i,value in enumerate((40,40,200,200)):
                Image.new("RGB",(64,64),(value,)*3).save(p/f"f{i:02d}.png")
            video=p/"cut.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-i",str(p/"f%02d.png"),"-c:v","libx264","-crf","0","-pix_fmt","yuv420p",str(video)],check=True)
            regions={"face":(0,0,1,1)}
            windows=[{"start_frame":0,"end_frame_exclusive":2,"max_active_fraction":{"face":0}},
                     {"start_frame":2,"end_frame_exclusive":4,"max_active_fraction":{"face":0}}]
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                report=q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,max_dark_fraction=1,
                    max_flicker_candidates=10,regions=regions,region_motion_windows=windows)
                self.assertEqual(decode.call_count,1)
            self.assertTrue(report["passed"])
            self.assertEqual(report["inspection"]["regions"]["face"]["active_pairs"],1)
            self.assertEqual([w["regions"]["face"]["active_pairs"] for w in report["inspection"]["region_motion_windows"]],[0,0])
            with patch.object(q,"_decode_rgb") as decode:
                with self.assertRaisesRegex(ValueError,"window bounds"):
                    q.validate_render_delivery(video,width=64,height=64,frames=4,fps=24,regions=regions,
                        region_motion_windows=[{**windows[0],"end_frame_exclusive":5}])
                decode.assert_not_called()
