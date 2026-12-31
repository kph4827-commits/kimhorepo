import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine import clip_assembly as c
class SingleCopyPolicy(unittest.TestCase):
    def test_reject_multiple_and_irregular_cadence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.mp4"
            with self.assertRaisesRegex(ValueError,"single clip"):c.assemble_verified_clips([(p,{},2)]*2,Path(d)/"out.mp4",fps=24,width=32,height=32,copy_single=True)
        payload={"frames":[{"best_effort_timestamp_time":t} for t in ("0","0.02","0.083333")]}
        with patch.object(c.subprocess,"check_output",return_value=json.dumps(payload)):
            with self.assertRaisesRegex(ValueError,"cadence"):c._validate_copy_cadence("x",24,3,10)
