import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m


def contract(xs):
    return {"schema_version":1,"fps":24,"poses":[
        {"shoulder":[0,0,0],"elbow":[0,1,0],"hand":[x,0,0],"clamped":False}
        for x in xs]}


class BimanualValidationReuseTests(unittest.TestCase):
    def test_validation_and_hysteresis_without_vector_conversion(self):
        a,b=contract([0]*6),contract([.1,.16,.16,.16,.1,.3])
        with patch.object(m,"_vec",side_effect=AssertionError("unnecessary conversion")):
            result=m.combine_bimanual_motion(a,b,release_distance=.2)
        self.assertEqual([e["frame"] for e in result["contact_events"]],[0,5])
        self.assertEqual(result["poses"],a["poses"])
        self.assertEqual(result["secondary_poses"],b["poses"])
        result["poses"][0]["hand"][0]=99
        self.assertEqual(a["poses"][0]["hand"][0],0)
        self.assertEqual(result["poses"][1]["hand"][0],0)

    def test_all_joint_vectors_still_validated(self):
        for side in (0,1):
            for joint in ("shoulder","elbow","hand"):
                for invalid in ([0,0], [0,0,float("nan")], [0,0,True]):
                    a,b=contract([0,0]),contract([0,0])
                    (a,b)[side]["poses"][-1][joint]=invalid
                    with self.subTest(side=side,joint=joint,invalid=invalid):
                        with self.assertRaises(ValueError):
                            m.combine_bimanual_motion(a,b)

    def test_long_motion_contact_boundaries_and_pack_roundtrip(self):
        a=contract([0]*10001)
        b=contract([.3]*4000+[.1]*3000+[.3]*3001)
        result=m.combine_bimanual_motion(a,b)
        self.assertEqual([e["frame"] for e in result["contact_events"]],[4000,7000])
        self.assertEqual(m.unpack_motion_contract(m.pack_motion_contract(result)),result)
