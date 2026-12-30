import unittest,tempfile,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import compare_audio_waveform
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class SegmentLimits(unittest.TestCase):
    def test_distinct_thresholds_and_empty_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for f,v in ((a,[1000]*10),(b,[1000]*5+[500]*5)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<10h",*v))
            kw=dict(sample_rate=8000,total_samples=10,segment_windows=[(0,5),(5,10)],max_segment_rms_error=100)
            r=compare_audio_waveform(a,b,**kw,segment_limits=[{},{"max_rms_error":500}])
            self.assertTrue(r["passed"]);self.assertEqual(r["metric_scan_sample_frames"],10)
            self.assertFalse(compare_audio_waveform(a,b,**kw)["passed"])
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,**{**kw,"segment_windows":[]})
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,**kw,segment_limits=[{},{"min_similarity":2}])

    def test_peak_gate_catches_single_sample_spike(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for f,values in ((a,[0]*100),(b,[0]*99+[1000])):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<100h",*values))
            kw=dict(sample_rate=8000,total_samples=100,max_rms_error=100,segment_windows=[(0,50),(50,100)])
            self.assertTrue(compare_audio_waveform(a,b,**kw)["passed"])
            r=compare_audio_waveform(a,b,**kw,max_segment_peak_error=500)
            self.assertFalse(r["passed"]);self.assertTrue(r["segments"][0]["passed"])
            self.assertFalse(r["segments"][1]["passed"]);self.assertEqual(r["peak_error"],1000)
            self.assertTrue(compare_audio_waveform(a,b,**kw,max_segment_peak_error=500,segment_limits=[{},{"max_peak_error":1000}])["passed"])
            self.assertFalse(compare_audio_waveform(a,b,**kw,max_peak_error=999)["passed"])


    def test_stereo_peak_location_and_ties(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for f,values in ((a,[0]*20),(b,[0]*5+[1000]+[0]*10+[1000]+[0]*3)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(2);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<20h",*values))
            kw=dict(sample_rate=8000,total_samples=10,channels=2,segment_windows=[(0,2),(2,5),(5,10)])
            r=compare_audio_waveform(a,b,**kw,include_peak_location=True)
            self.assertEqual(r["peak_error_location"],{"sample_frame":2,"channel":1})
            self.assertIsNone(r["segments"][0]["peak_error_location"])
            self.assertEqual(r["segments"][2]["peak_error_location"],{"sample_frame":8,"channel":0})
            self.assertEqual(r["metric_scan_sample_frames"],10)
            baseline=compare_audio_waveform(a,b,**kw)
            self.assertEqual(r["peak_error"],baseline["peak_error"])
            self.assertNotIn("peak_error_location",baseline)

    def test_stereo_affected_frame_fraction_and_segment_gate(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for f,values in ((a,[0]*20),(b,[0]*10+[500,500]+[0]*2+[500,0]+[0]*4)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(2);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<20h",*values))
            kw=dict(sample_rate=8000,total_samples=10,channels=2,segment_windows=[(0,5),(5,10)],error_frame_threshold=100)
            r=compare_audio_waveform(a,b,**kw,max_error_frame_fraction=.2,max_segment_error_frame_fraction=.2)
            self.assertEqual((r["error_sample_frames"],r["error_frame_fraction"]),(2,.2))
            self.assertFalse(r["passed"]);self.assertEqual(r["segments"][1]["error_frame_fraction"],.4)
            self.assertTrue(compare_audio_waveform(a,b,**kw,max_segment_error_frame_fraction=.2,segment_limits=[{},{"max_error_frame_fraction":.4}])["passed"])
            with self.assertRaisesRegex(ValueError,"error frame fraction"):
                compare_audio_waveform(a,b,sample_rate=8000,total_samples=10,max_error_frame_fraction=.2)

    def test_encoded_lossless_offset_comparison(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            ref=Path(d)/"ref.wav";encoded=Path(d)/"encoded.flac"
            with wave.open(str(ref),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000)
                w.writeframes(struct.pack("<40h",*range(0,400,10)))
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(ref),"-c:a","flac",str(encoded)],check=True)
            r=compare_audio_waveform(encoded,ref,sample_rate=8000,total_samples=20,start_sample=10,reference_start_sample=10,max_rms_error=0)
            self.assertTrue(r["passed"]);self.assertEqual(r["rms_error"],0)
            different=compare_audio_waveform(ref,ref,sample_rate=8000,total_samples=20,start_sample=10,max_rms_error=0)
            self.assertEqual(different["decoded_streams"],2);self.assertFalse(different["passed"])
            with self.assertRaisesRegex(ValueError,"sample offset"):
                compare_audio_waveform(encoded,ref,sample_rate=8000,total_samples=20,max_samples=25,start_sample=6)

    def test_scene_review_actual_aac_comparison_one_decode_pair(self):
        import math,subprocess
        from video_engine.decoded_quality import compare_scene_audio_waveform
        with tempfile.TemporaryDirectory() as d:
            ref=Path(d)/"ref.wav";encoded=Path(d)/"encoded.m4a"
            values=[int(3000*math.sin(i*2*math.pi*440/16000)) for i in range(4000)]
            with wave.open(str(ref),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(struct.pack("<4000h",*values))
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(ref),"-c:a","aac","-b:a","64k",str(encoded)],check=True)
            review={"sample_rate":16000,"total_samples":4000,"windows":[{"scene_id":"a","start_sample":0,"end_sample_exclusive":2000},{"scene_id":"b","start_sample":2000,"end_sample_exclusive":4000}]}
            r=compare_scene_audio_waveform(encoded,ref,review,min_similarity=.8,scene_limits={"b":{"max_rms_error":1200}})
            self.assertTrue(r["passed"]);self.assertEqual(r["decoded_streams"],2)
            self.assertEqual([x["scene_id"] for x in r["segments"]],["a","b"])
            self.assertEqual(r["metric_scan_sample_frames"],4000)
            with self.assertRaisesRegex(ValueError,"scene audio limit"):
                compare_scene_audio_waveform(encoded,ref,review,scene_limits={"unknown":{}})

    def test_scene_waveform_mux_alignment_gate(self):
        import math,subprocess
        from unittest.mock import patch
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            ref=Path(d)/"ref.wav";encoded=Path(d)/"mux.mp4"
            values=[int(3000*math.sin(i*2*math.pi*440/16000)) for i in range(4000)]
            with wave.open(str(ref),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(struct.pack("<4000h",*values))
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=64x64:r=24:d=0.25","-i",str(ref),"-c:v","libx264","-c:a","aac","-b:a","64k",str(encoded)],check=True)
            review={"sample_rate":16000,"total_samples":4000,"windows":[{"scene_id":"a","start_sample":0,"end_sample_exclusive":4000}]}
            r=q.compare_scene_audio_waveform(encoded,ref,review,av_tolerance_ms=30,min_similarity=.8)
            self.assertTrue(r["passed"]);self.assertTrue(r["av_alignment"]["measurable"])
            self.assertEqual(r["decoded_streams"],2)
            with patch.object(q,"inspect_av_alignment",return_value={"passed":False}):
                self.assertFalse(q.compare_scene_audio_waveform(encoded,ref,review,av_tolerance_ms=30)["passed"])
            with self.assertRaises(ValueError):q.compare_scene_audio_waveform(encoded,ref,review,av_tolerance_ms=-1)

    def test_scene_waveform_rejects_actual_longer_video_timeline(self):
        import math,subprocess
        from video_engine.decoded_quality import compare_scene_audio_waveform
        with tempfile.TemporaryDirectory() as d:
            ref=Path(d)/"ref.wav";encoded=Path(d)/"long.mp4"
            values=[int(3000*math.sin(i*2*math.pi*440/16000)) for i in range(4000)]
            with wave.open(str(ref),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(struct.pack("<4000h",*values))
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=64x64:r=24:d=0.5","-i",str(ref),"-c:v","libx264","-c:a","aac","-b:a","64k",str(encoded)],check=True)
            review={"sample_rate":16000,"total_samples":4000,"windows":[{"scene_id":"a","start_sample":0,"end_sample_exclusive":4000}]}
            r=compare_scene_audio_waveform(encoded,ref,review,timeline_tolerance_ms=30,av_tolerance_ms=30,min_similarity=.8)
            self.assertFalse(r["passed"])
            self.assertAlmostEqual(r["timeline_duration"]["error_ms"]["video"],250,places=2)
            self.assertFalse(r["av_alignment"]["passed"])
            self.assertEqual(r["decoded_streams"],2)
