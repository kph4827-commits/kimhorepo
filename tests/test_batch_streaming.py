import unittest
from unittest.mock import patch
from video_engine import render_job_cache as m
class BatchStreamingTests(unittest.TestCase):
    def test_prepare_interleaves_materialize(self):
        job={"start_frame":0,"end_frame_exclusive":2,"frames":2,"fps":24}
        motion={"schema_version":1,"fps":24,"poses":[0,1]}
        events=[]
        prepare=m._prepare_scene_job
        def p(*a,**kw):events.append("prepare");return prepare(*a,**kw)
        def materialize(*a,**kw):events.append("render");return {"cache_hit":False}
        with patch.object(m,"_prepare_scene_job",side_effect=p),patch.object(m,"_materialize_prepared",side_effect=materialize):
            m.materialize_scene_jobs(".", "1",[job]*3,motion)
        self.assertEqual(events,["prepare","render"]*3)
