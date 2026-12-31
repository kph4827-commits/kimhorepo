import tempfile,unittest,wave,json,copy,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie
from video_engine.story_quality_report import write_story_quality_report,compare_story_quality_reports
from video_engine.story_quality_compare_cli import main,write_story_quality_comparison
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
            aa=root/"a.json";bb=root/"b.json";comp=root/"compare.json"
            aa.write_text(json.dumps(a));bb.write_text(json.dumps(again))
            self.assertEqual(main([str(aa),str(bb),str(comp)]),0)
            self.assertEqual(main([str(aa),str(bb),str(comp),"--max-timing-drift-ms","0.1","--max-level-drift-db","0.1","--max-packet-drift-ms","0.1"]),0)
            cue_id=again["voice_manifest"]["cues"][0]["index"]
            cue_shift=copy.deepcopy(again);cue_shift["result"]["levels"]["cues"][0]["rms_dbfs"]+=2.
            bb.write_text(json.dumps(cue_shift))
            self.assertEqual(main([str(aa),str(bb),str(comp),"--cue-level-drift-db",f"{cue_id}=1"]),4)
            action=json.loads(comp.read_text())["result"]["actionable_drift"]
            self.assertEqual(main([str(aa),str(bb),str(comp),"--compact-review","--cue-level-drift-db",f"{cue_id}=1"]),4)
            compact=json.loads(comp.read_text())["result"]
            self.assertEqual(compact["actionable_cue_metrics"][0]["cue_index"],cue_id)
            self.assertNotIn("private words",comp.read_text())
            self.assertEqual(action[0]["scope"],f"cue:{cue_id}");self.assertEqual(action[0]["metric"],"rms_dbfs")
            self.assertEqual(main([str(aa),str(bb),str(comp),"--cue-level-drift-db",f"{cue_id}=3"]),0)
            self.assertEqual(main([str(aa),str(bb),str(comp),"--cue-level-drift-db","999=1"]),2)
            shifted=copy.deepcopy(again);shifted["result"]["timing"]["start_offset_ms"]+=2.
            bb.write_text(json.dumps(shifted))
            self.assertEqual(main([str(aa),str(bb),str(comp),"--max-timing-drift-ms","1"]),4)
            self.assertEqual(json.loads(comp.read_text())["result"]["drift_status"],"fail")
            missing=copy.deepcopy(again);missing["result"]["timing"]["start_offset_ms"]=None
            bb.write_text(json.dumps(missing))
            self.assertEqual(main([str(aa),str(bb),str(comp),"--max-timing-drift-ms","1"]),3)
            bb.write_text(json.dumps(again))
            self.assertEqual(main([str(aa),str(bb),str(comp)]),0)
            got=json.loads(comp.read_text())
            self.assertEqual(got["baseline_report_sha256"],hashlib.sha256(aa.read_bytes()).hexdigest())
            bb.write_text(json.dumps(failed));self.assertEqual(main([str(aa),str(bb),str(comp)]),4)
            aa.write_text(json.dumps(b));bb.write_text(json.dumps(b));self.assertEqual(main([str(aa),str(bb),str(comp)]),3)
            before=comp.read_bytes();bb.write_text(json.dumps(a));self.assertEqual(main([str(aa),str(bb),str(comp)]),2)
            self.assertEqual(comp.read_bytes(),before)
            with self.assertRaises(ValueError):write_story_quality_comparison(aa,bb,aa)
            print("STORY_REPORT",a["result"]["status"],b["result"]["status"],a["source_bytes"])
