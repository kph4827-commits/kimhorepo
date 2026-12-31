"""Render repeated nonconsecutive poses and compare actual decoded output."""
import tempfile,shutil,unittest,json
from pathlib import Path
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.render_job_cache import materialize_scene_job
from video_engine.decoded_quality import compare_mp4,_decode_rgb,inspect_mp4
from video_engine import clip_assembly
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class RepeatPosePipeline(unittest.TestCase):
    def test_repeat_pose_output_parity(self):
        motion=arm_motion_contract((.61,0,1.65),[(.61,0,.95),(.61,-.7,1.65),(.61,0,.95),(.61,-.7,1.65)],(1,0,0),steps_per_segment=1,upper=.4,lower=.4)
        job=scene_render_jobs(build_frame_scene_contract(["Robot"],[Scene(Shot("repeated",4/24),("Robot",))]))[0]
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            common=dict(cache_root=d,version="42",job=job,motion=motion,renderer=renderer,resolution=(96,96),samples=2,reuse_static_frames=True)
            baseline=materialize_scene_job(**common)
            repeated=materialize_scene_job(**common,reuse_repeated_frames=True)
            self.assertEqual([r["rendered_frames"] for r in reports],[4,2])
            self.assertEqual([r["validated_png_decodes"] for r in reports],[4,2])
            self.assertEqual([r["png_difference_evaluations"] for r in reports],[3,1])
            old_size=len(json.dumps({"schema_version":1,"fps":24,"poses":motion["poses"]}).encode())
            self.assertLess(reports[0]["motion_input_bytes"],old_size)
            print("MOTION_INPUT_BYTES",old_size,reports[0]["motion_input_bytes"])
            qa=inspect_mp4(baseline["path"],luminance=True)
            qb=inspect_mp4(repeated["path"],luminance=True)
            self.assertEqual(qa,qb)
            print("PNG_DECODES",[r["validated_png_decodes"] for r in reports],"LUMA_PARITY",qa["luminance"]==qb["luminance"])
            q=compare_mp4(repeated["path"],_decode_rgb(baseline["path"],96,96),structural=True)
            self.assertTrue(q["exact"],q);self.assertEqual(q["block_luma_ssim"],1.)
            self.assertNotEqual(baseline["path"],repeated["path"])
            clip=(repeated["path"],repeated["manifest"]["artifact"],4)
            with patch.object(clip_assembly,"verify_stage_artifact",wraps=clip_assembly.verify_stage_artifact) as verify,patch.object(clip_assembly,"_probe",wraps=clip_assembly._probe) as probe:
                out=clip_assembly.assemble_verified_clips([clip,clip],Path(d)/"combined.mp4",fps=24,width=96,height=96)
            self.assertEqual((out["frames"],verify.call_count,probe.call_count),(8,2,2))
            copied_path=Path(d)/"copy.mp4"
            with patch.object(clip_assembly.subprocess,"check_output",wraps=clip_assembly.subprocess.check_output) as probe:
                copied=clip_assembly.assemble_verified_clips([clip],copied_path,fps=24,width=96,height=96,copy_single=True)
            self.assertEqual(probe.call_count,2)
            print("COPY_PROBES",probe.call_count)
            self.assertTrue(copied["stream_copied"])
            parity=compare_mp4(copied_path,_decode_rgb(repeated["path"],96,96))
            self.assertTrue(parity["exact"]);self.assertEqual(copied["frames"],4)
            print("PAIR_DIFFS",[r["png_difference_evaluations"] for r in reports],"STREAM_COPY",copied["stream_copied"],"COPY_EXACT",parity["exact"])
            print("RENDER_COUNTS", [r["rendered_frames"] for r in reports],"EXACT",q["exact"],"SSIM",q["block_luma_ssim"],"ASSEMBLED",out["frames"],"INPUT_HASHES",verify.call_count,"PROBES_INCL_OUTPUT",probe.call_count)
