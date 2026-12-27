import unittest,math
from PIL import Image
from video_engine.rig import Bone,pose,two_bone_ik
from video_engine.pose_motion import angle_lerp,sample_pose
from video_engine.pose_render import render_pose
from video_engine.parallax import parallax

class RigTests(unittest.TestCase):
    def test_ik(self):
        a,b=two_bone_ik((6,4),5,5)
        p=pose([Bone("upper",None,5,a),Bone("lower","upper",5,b)])
        self.assertAlmostEqual(p["lower"][1][0],6)
        self.assertAlmostEqual(p["lower"][1][1],4)
    def test_motion(self):
        self.assertEqual(angle_lerp(350,10,.5),360)
        self.assertEqual(sample_pose([(0,{"a":0}),(1,{"a":90})],.5)["a"],45)
    def test_render(self):
        self.assertEqual(render_pose((64,64),pose([Bone("a",None,20)],(10,10))).size,(64,64))
    def test_parallax(self):
        self.assertEqual(parallax((32,16),[(Image.new("RGBA",(8,16),"red"),.5)],7).getpixel((31,0)),(255,0,0,255))
