import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class PackedXYZReuse(unittest.TestCase):
    def test_exact_coordinates_and_no_float_conversion(self):
        p={"shoulder":[0,0,0],"elbow":[0,1,0],"hand":[1,1,0],"clamped":False}
        c={"schema_version":1,"fps":24,"poses":[p,p]}
        with patch.object(m,"_vec",side_effect=AssertionError("unnecessary float conversion")):
            expanded=m.unpack_motion_contract(m.pack_motion_contract(c))
        self.assertEqual(expanded,c)
        self.assertIs(type(expanded["poses"][0]["hand"][0]),int)
        expanded["poses"][0]["hand"][0]=99
        self.assertEqual(expanded["poses"][1]["hand"][0],1)
