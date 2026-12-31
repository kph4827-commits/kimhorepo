import struct
import unittest
from video_engine.kimho_gpu_raster import rasterize_tiles,CLEAR_DEPTH

def tri(points,color,z):
    return {"vertices":[(x*16,y*16,z) for x,y in points],"rgb":color}

class RasterTests(unittest.TestCase):
    def test_shared_edge_no_cracks_or_double_coverage(self):
        a=tri([(2,2),(6,2),(6,6)],(255,0,0),200)
        b=tri([(2,2),(6,6),(2,6)],(0,255,0),200)
        r=rasterize_tiles([a,b],8,8,tile_size=4)
        self.assertEqual((r.covered_samples,r.depth_writes),(16,16))
        d=struct.unpack("<64I",r.depth_u32le)
        self.assertEqual(sum(v!=CLEAR_DEPTH for v in d),16)
        self.assertTrue(all(d[y*8+x]==200 for y in range(2,6) for x in range(2,6)))
        self.assertEqual(r.rgb,rasterize_tiles([a,b],8,8,tile_size=8).rgb)

    def test_near_depth_and_winding(self):
        a=tri([(0,0),(8,0),(0,8)],(255,0,0),1000)
        b=tri([(0,8),(8,0),(0,0)],(0,0,255),10)
        near=rasterize_tiles([a,b],8,8)
        self.assertEqual(near.rgb,rasterize_tiles([b,a],8,8).rgb)
        self.assertEqual(near.rgb[:3],bytes((0,0,255)))
        self.assertEqual(struct.unpack_from("<I",near.depth_u32le)[0],10)

    def test_interpolated_depth_known_center(self):
        r=rasterize_tiles([{"vertices":[(0,0,0),(64,0,400),(0,64,800)],"rgb":(1,2,3)}],4,4)
        self.assertEqual(struct.unpack_from("<I",r.depth_u32le)[0],150)

    def test_bounded_work_and_sparse_boxes(self):
        shapes=[tri([(i,i),(i+4,i),(i,i+4)],(23,45,67),i) for i in range(0,48,4)]
        r=rasterize_tiles(shapes,64,64,tile_size=8)
        q=rasterize_tiles(shapes,64,64,tile_size=16)
        self.assertEqual((r.rgb,r.depth_u32le),(q.rgb,q.depth_u32le))
        self.assertEqual(r.candidate_pixels,12*16)
        print("Raster candidate tests:",64*64*len(shapes),"full-screen ->",r.candidate_pixels,"bounded")
        with self.assertRaisesRegex(ValueError,"budget"):rasterize_tiles(shapes,64,64,max_candidate_pixels=191)
        with self.assertRaisesRegex(ValueError,"vertex"):rasterize_tiles([{"vertices":[(0,0,-1)]*3,"rgb":(0,0,0)}],8,8)

    def test_degenerate_and_clipped(self):
        r=rasterize_tiles([tri([(0,0),(1,1),(2,2)],(255,255,255),0),tri([(-9,-9),(-8,-9),(-9,-8)],(255,0,0),0)],8,8)
        self.assertEqual(r.depth_writes,0)
        self.assertEqual(r.rgb,bytes(8*8*3))
