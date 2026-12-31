import json
import unittest

from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract, unpack_scene_render_plan
from video_engine.story_gpu_dispatch import (
    build_scene_gpu_dispatch, iter_gpu_dispatches, reference_pixel_coordinates,
)


class SceneGpuDispatchTests(unittest.TestCase):
    def setUp(self):
        self.contract = build_frame_scene_contract(
            ["A", "B"], [Scene(Shot("a", .5), ("A",)), Scene(Shot("b", .5), ("B",))],
            fps=24,
        )

    def test_padded_lanes_and_exact_cpu_coverage(self):
        plan = build_scene_gpu_dispatch(self.contract, resolution=(9, 7), workgroup_size=(4, 4))
        coords = list(reference_pixel_coordinates(plan))
        expected = {(f, y, x) for f in range(24) for y in range(7) for x in range(9)}
        self.assertEqual(set(coords), expected)
        self.assertEqual(len(coords), len(expected))
        self.assertEqual(plan["padded_invocations"], 24 * 12 * 8)
        self.assertEqual(plan["useful_invocations"], len(expected))

    def test_group_budget_splits_without_crossing_scenes(self):
        plan = build_scene_gpu_dispatch(self.contract, resolution=(9, 7),
                                        workgroup_size=(4, 4), max_groups_per_dispatch=30)
        jobs = unpack_scene_render_plan(plan["render_plan"])
        self.assertEqual([j["frames"] for j in jobs], [5, 5, 2, 5, 5, 2])
        self.assertEqual([j["character_ids"] for j in jobs[:3]], [jobs[0]["character_ids"]] * 3)
        self.assertNotEqual(jobs[2]["scene_id"], jobs[3]["scene_id"])
        self.assertEqual([d["start_frame"] for d in iter_gpu_dispatches(plan)], [0, 5, 10, 12, 17, 22])
        self.assertTrue(all(a*b*c <= 30 for a, b, c in
                            (d["group_counts"] for d in iter_gpu_dispatches(plan))))

    def test_determinism_json_roundtrip(self):
        plan = build_scene_gpu_dispatch(self.contract)
        self.assertEqual(plan, build_scene_gpu_dispatch(self.contract))
        self.assertEqual(plan, json.loads(json.dumps(plan)))
        self.assertEqual(list(iter_gpu_dispatches(plan)), list(iter_gpu_dispatches(json.loads(json.dumps(plan)))))

    def test_invalid_limits_and_single_frame_budget(self):
        for kwargs in ({"resolution": [0, 1]}, {"workgroup_size": [32, 32]},
                       {"max_groups_per_dispatch": True}, {"max_frames_per_dispatch": 0},
                       {"max_total_invocations": 1}, {"max_groups_per_dispatch": 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                build_scene_gpu_dispatch(self.contract, **kwargs)

    def test_cpu_reference_guard(self):
        plan = build_scene_gpu_dispatch(self.contract)
        with self.assertRaisesRegex(ValueError, "CPU reference"):
            list(reference_pixel_coordinates(plan, max_invocations=1))

    def test_existing_timeline_rejection(self):
        invalid = {**self.contract, "frame_count": 25}
        with self.assertRaisesRegex(ValueError, "Incomplete timeline"):
            build_scene_gpu_dispatch(invalid)

    def test_tampered_invocation_counts_cannot_bypass_cpu_guard(self):
        plan = build_scene_gpu_dispatch(self.contract)
        plan["padded_invocations"] = 1
        with self.assertRaisesRegex(ValueError, "invocation count"):
            list(reference_pixel_coordinates(plan, max_invocations=1))

    def test_actual_device_limits_are_checked_before_dispatch(self):
        from video_engine.story_gpu_dispatch import validate_scene_gpu_dispatch
        plan = build_scene_gpu_dispatch(self.contract, resolution=(9, 7), workgroup_size=(4, 4))
        self.assertEqual(validate_scene_gpu_dispatch(plan, max_group_counts=(3, 2, 12)), plan["padded_invocations"])
        for kwargs in ({"max_group_counts": (2, 2, 12)}, {"max_group_counts": (3, 2, 11)},
                       {"max_workgroup_size": (3, 4, 1)}, {"max_workgroup_invocations": 15},
                       {"max_groups_per_dispatch": 71}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "device limits"):
                next(iter_gpu_dispatches(plan, **kwargs))

    def test_invalid_later_job_prevents_first_command(self):
        plan = build_scene_gpu_dispatch(self.contract)
        plan["render_plan"]["jobs"][-1]["start_frame"] += 1
        with self.assertRaisesRegex(ValueError, "contiguous GPU job"):
            next(iter_gpu_dispatches(plan))

    def test_reject_duplicate_job_and_scene_offset(self):
        from copy import deepcopy
        plan = build_scene_gpu_dispatch(self.contract)
        bad = deepcopy(plan)
        bad["render_plan"]["jobs"][1]["id"] = bad["render_plan"]["jobs"][0]["id"]
        with self.assertRaisesRegex(ValueError, "contiguous GPU job"):
            list(iter_gpu_dispatches(bad))
        bad = deepcopy(plan)
        bad["render_plan"]["jobs"][1]["scene_start_frame"] = 1
        with self.assertRaisesRegex(ValueError, "scene-relative"):
            list(iter_gpu_dispatches(bad))

    def test_device_planner_reduces_tile_and_frames_without_quality_change(self):
        from video_engine.story_gpu_dispatch import build_device_scene_gpu_dispatch
        limits = {"max_group_counts": [32, 32, 3], "max_workgroup_size": [4, 4, 1],
                  "max_workgroup_invocations": 8, "max_groups_per_dispatch": 100}
        plan = build_device_scene_gpu_dispatch(self.contract, device_limits=limits,
                                               resolution=(9, 7))
        self.assertEqual(plan["resolution"], [9, 7])
        self.assertEqual(plan["frame_count"], 24)
        self.assertTrue(plan["workgroup_size"][0]*plan["workgroup_size"][1] <= 8)
        self.assertTrue(all(d["group_counts"][2] <= 3 for d in iter_gpu_dispatches(plan, **limits)))
        self.assertEqual(len(set(reference_pixel_coordinates(plan))), 24*9*7)

    def test_device_planner_enlarges_tile_for_spatial_limits(self):
        from video_engine.story_gpu_dispatch import build_device_scene_gpu_dispatch
        limits = {"max_group_counts": [2, 2, 24], "max_workgroup_size": [16, 16, 1],
                  "max_workgroup_invocations": 256, "max_groups_per_dispatch": 65535}
        plan = build_device_scene_gpu_dispatch(self.contract, device_limits=limits,
                                               resolution=(32, 32))
        self.assertEqual(plan["workgroup_size"], [16, 16, 1])
        self.assertEqual(plan["groups_xy"], [2, 2])

    def test_device_planner_rejects_unrepresentable_and_bad_capability(self):
        from video_engine.story_gpu_dispatch import build_device_scene_gpu_dispatch
        limits = {"max_group_counts": [1, 1, 24], "max_workgroup_size": [4, 4, 1],
                  "max_workgroup_invocations": 16, "max_groups_per_dispatch": 65535}
        with self.assertRaisesRegex(ValueError, "spatial dispatch splitting"):
            build_device_scene_gpu_dispatch(self.contract, device_limits=limits, resolution=(32, 32))
        with self.assertRaisesRegex(ValueError, "capability fields"):
            build_device_scene_gpu_dispatch(self.contract, device_limits={})
        with self.assertRaisesRegex(ValueError, "device limits"):
            build_device_scene_gpu_dispatch(self.contract, device_limits={**limits,"max_group_counts":[1,1,True]})

    def test_device_planner_selects_tile_that_fits_invocation_budget(self):
        from video_engine.story_gpu_dispatch import build_device_scene_gpu_dispatch
        limits = {"max_group_counts": [65535, 65535, 24], "max_workgroup_size": [32, 32, 1],
                  "max_workgroup_invocations": 256, "max_groups_per_dispatch": 65535}
        plan = build_device_scene_gpu_dispatch(self.contract, device_limits=limits,
                                               resolution=(9, 7), max_total_invocations=24*9*7)
        self.assertEqual(plan["padded_invocations"], plan["useful_invocations"])
        with self.assertRaisesRegex(ValueError, "invocation budget"):
            build_device_scene_gpu_dispatch(self.contract, device_limits=limits,
                                            resolution=(9, 7), max_total_invocations=24*9*7-1)
