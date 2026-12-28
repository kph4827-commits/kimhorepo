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
