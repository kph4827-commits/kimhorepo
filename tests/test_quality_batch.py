import tempfile,unittest,json
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report
from video_engine.quality_batch import compare_quality_batch
class QualityBatchTests(unittest.TestCase):
    def test_actual_mixed_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);v=root/"v.mp4";a=Image.new("RGBA",(16,16),"red");b=Image.new("RGBA",(16,16),"white")
            def make(img,name):
                encode_mp4([img.tobytes()],v,16,16,4)
                compare_timed_mp4_report(v,[(0,a)],root/name,shot_windows=[("a",0,.25)])
            make(a,"a.json");make(b,"b.json");(root/"bad.json").write_text("{}")
            m=root/"m.json";dest=root/"out.json";m.write_text(json.dumps({"cases":[{"name":n,"baseline":"a.json","current":p} for n,p in [("pass","a.json"),("failure","b.json"),("missing","x.json"),("invalid","bad.json")]]}))
            r=compare_quality_batch(m,dest);self.assertEqual(r["counts"],{"pass":1,"failure":1,"inconclusive":0,"missing":1,"invalid":1})
            self.assertEqual(json.loads(dest.read_text()),r)
            with self.assertRaises(ValueError):compare_quality_batch(m,root/"a.json")
            print("QA_BATCH",r["counts"])
