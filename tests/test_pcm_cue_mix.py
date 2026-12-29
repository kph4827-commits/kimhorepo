import unittest,tempfile,wave,struct
from pathlib import Path
from video_engine.render_job_cache import mix_pcm_scene_cues
class PCMMixTests(unittest.TestCase):
    def test_overlap_and_clipping_block_equivalence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);paths={}
            for name,values in (("a",[20000]*4),("b",[20000]*4)):
                f=p/(name+".wav");paths[name]=f
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",*values))
            plan=dict(sample_rate=8000,total_samples=8,cues=[dict(id="a",start_sample=1,end_sample_exclusive=5,samples=4),dict(id="b",start_sample=3,end_sample_exclusive=7,samples=4)])
            for block in (1,3,8):
                out=p/f"mix{block}.wav";r=mix_pcm_scene_cues(plan,paths,out,block_samples=block)
                self.assertEqual((r["clipped_samples"],r["processed_source_samples"]),(2,8))
                with wave.open(str(out),"rb") as w:self.assertEqual(struct.unpack("<8h",w.readframes(8)),(0,20000,20000,32767,32767,20000,20000,0))
                with self.assertRaises(FileExistsError):mix_pcm_scene_cues(plan,paths,out)
            with self.assertRaises(ValueError):mix_pcm_scene_cues(plan,paths,p/"small.wav",max_input_bytes=1)
            self.assertFalse((p/"small.wav").exists())
