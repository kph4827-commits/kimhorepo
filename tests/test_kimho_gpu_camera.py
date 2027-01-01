import struct
import unittest
from video_engine.kimho_gpu_camera import project_camera_triangles
from video_engine.kimho_gpu_raster import rasterize_tiles,CLEAR_DEPTH

class CameraTests(unittest.TestCase):
    def test_known_projection_and_near_depth_order(self):
        a={"vertices":[(-1,-1,2),(1,-1,2),(0,1,2)],"rgb":(20,100,200)}
        b={"vertices":[(-2,-2,4),(2,-2,4),(0,2,4)],"rgb":(220,0,0)}
        result=project_camera_triangles([b,a],64,64,fov_y=90,near=1,far=10)
        self.assertEqual(result.input_triangles,2);self.assertEqual(len(result.triangles),2)
        self.assertEqual([p[:2] for p in result.triangles[1]["vertices"]],[(256,768),(768,768),(512,256)])
        self.assertLess(result.triangles[1]["vertices"][0][2],result.triangles[0]["vertices"][0][2])
        frame=rasterize_tiles(result.triangles,64,64)
        self.assertEqual(frame.rgb[(32*64+32)*3:(32*64+32)*3+3],bytes(a["rgb"]))
        self.assertGreater(frame.covered_samples,0)

    def test_clip_near_far_and_side_with_interpolated_colors(self):
        # Two triangles cross near/side and far planes, another fully behind.
        a={"vertices":[(-3,-1,0.5),(2,-1,3),(0,2,3)],"vertex_rgb":[(255,0,0),(0,255,0),(0,0,255)]}
        b={"vertices":[(-1,-1,5),(1,-1,5),(0,1,15)],"rgb":(100,80,60)}
        c={"vertices":[(0,0,-1),(1,0,-1),(0,1,-1)],"rgb":(0,0,0)}
        r=project_camera_triangles([a,b,c],64,48,fov_y=90,near=1,far=10)
        self.assertEqual((r.input_triangles,r.clipped_triangles,r.culled_triangles),(3,2,1))
        self.assertGreaterEqual(len(r.triangles),3)
        for t in r.triangles:
            for x,y,z in t["vertices"]:self.assertTrue(0<=x<=1024 and 0<=y<=768 and 0<=z<=65535)
        self.assertTrue(any(any(0<v<255 for v in rgb) for t in r.triangles if "vertex_rgb" in t for rgb in t["vertex_rgb"]))
        out=rasterize_tiles(r.triangles,64,48)
        self.assertGreater(out.depth_writes,0)
        print("Camera clip: 3 input triangles,",r.culled_triangles,"culled,",r.clipped_triangles,"clipped,",len(r.triangles),"projected")

    def test_offscreen_clipped_and_output_budget(self):
        out={"vertices":[(100,0,2),(110,1,2),(110,-1,2)],"rgb":(1,2,3)}
        self.assertEqual(project_camera_triangles([out],32,32).triangles,())
        inside={"vertices":[(-1,-1,3),(1,-1,3),(0,1,3)],"rgb":(1,2,3)}
        with self.assertRaisesRegex(ValueError,"budget"):
            project_camera_triangles([inside,inside],32,32,max_output_triangles=1)
        for bad in ({"near":0},{"fov_y":180},{"near":float("nan")},{"far":0.1}):
            with self.assertRaises(ValueError):project_camera_triangles([inside],32,32,**bad)
        with self.assertRaises(ValueError):
            project_camera_triangles([inside,{"vertices":[(float("nan"),0,1)]*3,"rgb":(0,0,0)}],32,32)

    def test_oversized_records_and_malformed_geometry_rejected(self):
        oversized={"vertices":[(0,0,2),(1,0,2),(0,1,2)],"rgb":(0,0,0)}
        oversized.update({str(i):0 for i in range(10000)})
        for fn in (project_camera_triangles,rasterize_tiles):
            with self.assertRaises(ValueError):fn([oversized],16,16)
        for v in (float("inf"),float("nan"),10**100,True):
            bad={"vertices":[(v,0,2),(1,0,2),(0,1,2)],"rgb":(0,0,0)}
            with self.assertRaises(ValueError):project_camera_triangles([bad],16,16)
            with self.assertRaises(ValueError):rasterize_tiles([bad],16,16)
