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

    def test_incremental_edges_match_direct_reference_random_subpixels(self):
        import random
        rng=random.Random(155)
        def edge(a,b,x,y):return (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])
        def top(a,b):return b[1]<a[1] or (a[1]==b[1] and b[0]>a[0])
        for _ in range(12):
            tris=[{'vertices':[tuple([rng.randrange(-47,210),rng.randrange(-47,205),rng.randrange(65536)]) for j in range(3)],
                  'rgb':tuple(rng.randrange(256) for _ in range(3))} for i in range(7)]
            w,h=13,11;depth=[CLEAR_DEPTH]*(w*h);rgb=bytearray(w*h*3);covered=writes=0
            for t in tris:
                a,b,c=t['vertices'];area=edge(a,b,c[0],c[1]);
                if not area:continue
                if area<0:b,c=c,b;area=-area
                edges=[(b,c),(c,a),(a,b)]
                for y in range(h):
                    for x in range(w):
                        vals=[edge(i,j,x*16+8,y*16+8) for i,j in edges]
                        if not all(v>0 or (v==0 and top(i,j)) for v,(i,j) in zip(vals,edges)):continue
                        covered+=1;z=sum(v*p[2] for v,p in zip(vals,(a,b,c)))//area;idx=y*w+x
                        if z<depth[idx]:depth[idx]=z;rgb[3*idx:3*idx+3]=bytes(t['rgb']);writes+=1
            for tile in (4,8,16,32):
                got=rasterize_tiles(tris,w,h,tile_size=tile)
                self.assertEqual((got.rgb,got.depth_u32le,got.covered_samples,got.depth_writes),
                                 (bytes(rgb),struct.pack(f'<{w*h}I',*depth),covered,writes))
        print('Incremental edges: 48 randomized raster comparisons with direct reference')

    def test_vertex_color_interpolation_winding_and_depth_only(self):
        triangle={"vertices":[(0,0,10),(64,0,410),(0,64,810)],"vertex_rgb":[(240,0,0),(0,240,0),(0,0,240)]}
        full=rasterize_tiles([triangle],4,4,tile_size=4)
        self.assertEqual(full.rgb[:3],bytes((180,30,30)))
        self.assertEqual(struct.unpack_from("<I",full.depth_u32le)[0],160)
        reverse={"vertices":list(reversed(triangle["vertices"])),"vertex_rgb":list(reversed(triangle["vertex_rgb"]))}
        self.assertEqual(full,rasterize_tiles([reverse],4,4,tile_size=4))
        depth=rasterize_tiles([triangle],4,4,depth_only=True)
        self.assertEqual(depth.rgb,b"");self.assertEqual(depth.depth_u32le,full.depth_u32le)
        self.assertEqual((depth.covered_samples,depth.depth_writes),(full.covered_samples,full.depth_writes))
        for bad in ({**triangle,"rgb":(0,0,0)},{"vertices":triangle["vertices"],"vertex_rgb":[(0,0,0)]*2}):
            with self.assertRaises(ValueError):rasterize_tiles([bad],4,4,depth_only=True)

    def test_depth_pass_saves_rgb_buffer_and_keeps_occlusion(self):
        a=tri([(0,0),(256,0),(0,256)],(255,0,0),500)
        b=tri([(0,0),(256,0),(0,256)],(0,255,0),50)
        full=rasterize_tiles([a,b],256,256)
        depth=rasterize_tiles([a,b],256,256,depth_only=True)
        self.assertEqual(depth.depth_u32le,full.depth_u32le)
        self.assertEqual(depth.depth_writes,full.depth_writes)
        self.assertEqual(len(full.rgb),196608);self.assertEqual(len(depth.rgb),0)
        print("Depth-only RGB allocation:",len(full.rgb),"->",len(depth.rgb),"bytes; identical depth")

class SparseTileTests(unittest.TestCase):
    def test_sparse_high_resolution_depth_rgb_and_budget(self):
        triangles=[tri([(3,3),(5,3),(3,5)],(255,0,0),300),
                   tri([(509,509),(512,509),(509,512)],(0,255,0),20)]
        fine=rasterize_tiles(triangles,512,512,tile_size=4)
        coarse=rasterize_tiles(triangles,512,512,tile_size=32)
        self.assertEqual((fine.rgb,fine.depth_u32le),(coarse.rgb,coarse.depth_u32le))
        self.assertEqual((fine.covered_samples,fine.depth_writes),(coarse.covered_samples,coarse.depth_writes))
        self.assertLess(fine.tile_references,10)
        with self.assertRaisesRegex(ValueError,"budget"):
            rasterize_tiles(triangles,512,512,tile_size=4,max_tile_references=1)

