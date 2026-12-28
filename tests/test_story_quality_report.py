import tempfile,unittest,wave,json,copy
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie
from video_engine.story_quality_report import write_story_quality_report,compare_story_quality_reports
class StoryQualityReportTests(unittest.TestCase):
    def test_actual_atomic_report(self):
        story=compile_story(["A"],[Scene(Shot("last",1.1),("A",),dialogue=(Dialogue("A","private words",.85,1.1),))])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"in.wav";out=root/"v.mp4";dest=root/"r.json";rate=16000
            tone=(np.sin(np.arange(3800)*2*np.pi*440/rate)*3000).astype("<i2")
            with wave.open(str(p),"wb") as f:f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes(tone.tobytes())
            result=export_story_movie(story,{"last":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=30000/1001,dialogue_audio={0:p},audio_sample_rate=rate,dialogue_measure_output_levels=True)
            a=write_story_quality_report(out,result,dest);self.assertEqual(a["result"]["status"],"pass");self.assertEqual(json.loads(dest.read_text()),a)
            self.assertNotIn("private words",dest.read_text())
            b=write_story_quality_report(out,result,dest,packet_options={"max_packets":10});self.assertEqual(b["result"]["status"],"inconclusive")
            self.assertEqual(a["source_sha256"],b["source_sha256"])
            again=write_story_quality_report(out,result,dest)
            c=compare_story_quality_reports(a,again)
            self.assertTrue(c["passed"]);self.assertEqual(len(c["comparisons"]),4)
            with self.assertRaises(ValueError):compare_story_quality_reports(a,b)
            invalid=copy.deepcopy(a);invalid["result"]["status"]="fail"
            with self.assertRaises(ValueError):compare_story_quality_reports(a,invalid)
            failed=copy.deepcopy(a);failed["result"]["timing"].update(passed=False,reasons=["audio_start_offset"])
            failed["result"].update(status="fail",passed=False)
            self.assertTrue(compare_story_quality_reports(a,failed)["global_regression"])
            changed=copy.deepcopy(a);changed["source_sha256"]="0"*64
            with self.assertRaises(ValueError):compare_story_quality_reports(a,changed)
            prior=dest.read_bytes()
            with self.assertRaises(ValueError):write_story_quality_report(out,result,dest,max_source_bytes=1)
            self.assertEqual(dest.read_bytes(),prior)
            print("STORY_REPORT",a["result"]["status"],b["result"]["status"],a["source_bytes"])
