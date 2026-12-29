import json,tempfile,unittest
from pathlib import Path
from video_engine.blender_smoke import _write_motion_input
class CompactMotionInput(unittest.TestCase):
    def test_only_consumed_fields(self):
        p={"shoulder":[0,0,0],"elbow":[0,1,0],"hand":[1,1,0],"clamped":False}
        m={"schema_version":1,"fps":24,"poses":[p,p],"secondary_poses":[p,p],"contact_events":[{"frame":1,"event":"test"}]*100}
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"poses.json";n=_write_motion_input(file,m)
            self.assertEqual(json.loads(file.read_text()),{"poses":m["poses"],"secondary_poses":m["secondary_poses"]})
            self.assertEqual(n,file.stat().st_size);self.assertLess(n,len(json.dumps(m).encode()))

    def test_byte_cap_during_write(self):
        pose={"shoulder":[0,0,0],"elbow":[0,1,0],"hand":[1,1,0],"clamped":False,"note":"한글"*2000}
        motion={"poses":[pose,pose]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"poses.json"
            expected=_write_motion_input(p,motion)
            data=p.read_bytes()
            self.assertEqual(_write_motion_input(p,motion,max_bytes=expected),expected)
            self.assertEqual(p.read_bytes(),data)
            with self.assertRaisesRegex(ValueError,"Motion input byte budget exceeded"):
                _write_motion_input(p,motion,max_bytes=32)
            self.assertLessEqual(p.stat().st_size,32)
