import json
import unittest
from copy import deepcopy

from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch, reference_pixel_coordinates
from video_engine.story_gpu_runtime import iter_scene_tag_commands, iter_scene_tag_buffers


class SceneGpuRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.contract = build_frame_scene_contract(
            ["A", "B"], [Scene(Shot("opening", .5), ("A",)), Scene(Shot("next", .5), ("B",))], fps=24)
        self.plan = build_scene_gpu_dispatch(self.contract, resolution=(9, 7),
                                             workgroup_size=(4, 4), max_frames_per_dispatch=5)

    def test_cpu_tags_and_coverage(self):
        result = list(iter_scene_tag_buffers(self.plan))
        data = b"".join(row["buffer"] for row in result)
        self.assertEqual(len(data), 24*9*7*4)
        self.assertEqual(data, b"\x01\0\0\0"*(12*9*7) + b"\x02\0\0\0"*(12*9*7))
        self.assertTrue(all(row["backend"] == "cpu_reference" for row in result))
        self.assertEqual(len(set(reference_pixel_coordinates(self.plan))), len(data)//4)

    def test_external_wire_commands_and_exact_output(self):
        calls = []
        def backend(cmd):
            calls.append(cmd)
            return cmd["scene_tag"].to_bytes(4, "little") * (cmd["output_bytes"]//4)
        expected = list(iter_scene_tag_commands(self.plan))
        got = list(iter_scene_tag_buffers(self.plan, submit=backend))
        self.assertEqual(calls, expected)
        self.assertEqual(calls, json.loads(json.dumps(calls)))
        self.assertTrue(all(row["backend"] == "external" for row in got))
        self.assertEqual([row["buffer"] for row in got],
                         [row["buffer"] for row in iter_scene_tag_buffers(self.plan)])

    def test_preflight_rejects_before_any_submission(self):
        calls = []
        for kwargs in ({"max_total_bytes": 1}, {"max_job_bytes": 1}, {"max_jobs": 1},
                       {"device_limits": {"max_group_counts": (1, 1, 1)}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                next(iter_scene_tag_buffers(self.plan, submit=calls.append, **kwargs))
        bad = deepcopy(self.plan)
        bad["render_plan"]["jobs"][-1]["start_frame"] += 1
        with self.assertRaises(ValueError):
            next(iter_scene_tag_buffers(bad, submit=calls.append))
        self.assertEqual(calls, [])

    def test_wrong_buffer_stops_and_does_not_fallback(self):
        calls = []
        def bad_backend(cmd):
            calls.append(cmd["job_id"])
            return bytes(cmd["output_bytes"])
        with self.assertRaisesRegex(ValueError, "backend buffer"):
            list(iter_scene_tag_buffers(self.plan, submit=bad_backend))
        self.assertEqual(len(calls), 1)

    def test_plan_mutation_during_callback_cannot_change_later_commands(self):
        expected = list(iter_scene_tag_commands(self.plan))
        calls = []
        def backend(cmd):
            calls.append(deepcopy(cmd))
            self.plan["render_plan"]["jobs"].clear()
            return cmd["scene_tag"].to_bytes(4, "little")*(cmd["output_bytes"]//4)
        self.assertEqual(len(list(iter_scene_tag_buffers(self.plan, submit=backend))), len(expected))
        self.assertEqual(calls, expected)

    def test_streaming_does_not_submit_future_jobs(self):
        calls = []
        def backend(cmd):
            calls.append(cmd["job_id"])
            return cmd["scene_tag"].to_bytes(4, "little")*(cmd["output_bytes"]//4)
        result = iter_scene_tag_buffers(self.plan, submit=backend)
        first = next(result)
        self.assertEqual(calls, [first["job_id"]])
        result.close()
        self.assertEqual(len(calls), 1)
