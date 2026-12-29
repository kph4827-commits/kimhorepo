"""Lightweight real render to verify shared, cold-cache preflight identity."""
import json
import shutil
import subprocess
import tempfile
import time
import unittest

from video_engine.arm_ik3d import arm_motion_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.render_job_cache import materialize_scene_jobs


@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")), "Render tools unavailable")
class SharedRenderPreflightSmoke(unittest.TestCase):
    def test_same_job_two_requests_one_real_render(self):
        motion=arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.75,.4,1.0),(.45,.75,1.1),(.75,.4,1.0)],(0,0,1),fps=24,steps_per_segment=1,upper=.6,lower=.6,easing="sine")
        job=dict(start_frame=0,end_frame_exclusive=4,frames=4,fps=24,camera="wide")
        calls=[]
        def render(**kw):
            report=render_blender_motion_smoke(**kw,timeout=90)
            calls.append(report)
            return report
        start=time.monotonic()
        with tempfile.TemporaryDirectory() as root:
            results=materialize_scene_jobs(root,"preflight-smoke-v1",[job,job],motion,renderer=render,resolution=(64,64),samples=1,max_unique_rendered_pixel_samples=4*64*64,reuse_verified_jobs=True,encode_preset="ultrafast")
            self.assertEqual([x["cache_hit"] for x in results],[False,True])
            self.assertEqual(len(calls),1)
            self.assertEqual(results[0]["manifest"],results[1]["manifest"])
            meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames","-of","json",str(results[1]["path"])]))
            s=meta["streams"][0]
            self.assertEqual((s["codec_name"],s["width"],s["height"],s["avg_frame_rate"],int(s["nb_read_frames"])),("h264",64,64,"24/1",4))
            print(json.dumps({"status":"pass","cache_hits":[x["cache_hit"] for x in results],"render_calls":len(calls),"rendered_frames":calls[0]["rendered_frames"],"metadata":s,"seconds":round(time.monotonic()-start,3)}))
