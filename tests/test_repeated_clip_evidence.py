import unittest,tempfile
from unittest.mock import patch
from fractions import Fraction
from pathlib import Path
from video_engine import clip_assembly as c
class RepeatedClipEvidence(unittest.TestCase):
    def test_conflicting_evidence_rejected_before_encode(self):
        with tempfile.TemporaryDirectory() as d,patch.object(c,"verify_stage_artifact",return_value=True) as verify,patch.object(c,"_probe",return_value=("h264",32,32,"yuv420p",Fraction(24),3)) as probe,patch.object(c.subprocess,"run",side_effect=AssertionError("must not encode")):
            p=Path(d)/"clip.mp4"
            with self.assertRaisesRegex(ValueError,"Conflicting"):
                c.assemble_verified_clips([(p,{"a":1},3),(p,{"a":2},3)],Path(d)/"out.mp4",fps=24,width=32,height=32)
            self.assertEqual((verify.call_count,probe.call_count),(1,1))
