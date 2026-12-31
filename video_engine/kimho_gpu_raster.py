"""Original CPU reference for a bounded, tiled fixed-point raster pipeline.

Screen coordinates are signed 1/16-pixel units; depth is uint16 (smaller is
nearer), color is flat RGB8. Pixel centers, top-left coverage, and integer
barycentric depth interpolation are deterministic. No clipping in 3D space,
texture/shader program execution, antialiasing, or hardware acceleration.
"""
from array import array
from dataclasses import dataclass
import sys

RASTER_VERSION=1
CLEAR_DEPTH=0xffffffff
SUBPIXEL=16

@dataclass(frozen=True,slots=True)
class RasterResult:
    width:int
    height:int
    rgb:bytes
    depth_u32le:bytes
    candidate_pixels:int
    covered_samples:int
    depth_writes:int
    tile_references:int
    nondegenerate_triangles:int

def _edge(a,b,x,y):
    return (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])

def _top_left(a,b):
    dx=b[0]-a[0];dy=b[1]-a[1]
    return dy<0 or (dy==0 and dx>0)

def _color(row):
    if not isinstance(row,(list,tuple)) or len(row)!=3 or any(type(v) is not int or not 0<=v<=255 for v in row):
        raise ValueError("Invalid raster RGB")
    return bytes(row)

def rasterize_tiles(triangles,width,height,*,tile_size=8,background=(0,0,0),
                    max_candidate_pixels=8_000_000,max_tile_references=65536):
    if (type(width) is not int or type(height) is not int or not 1<=width<=512 or not 1<=height<=512
        or type(tile_size) is not int or tile_size not in (4,8,16,32)
        or type(max_candidate_pixels) is not int or not 1<=max_candidate_pixels<=16_000_000
        or type(max_tile_references) is not int or not 1<=max_tile_references<=131072
        or not isinstance(triangles,(list,tuple)) or len(triangles)>256):
        raise ValueError("Invalid raster workload budget")
    clear=_color(background);cols=(width+tile_size-1)//tile_size;rows=(height+tile_size-1)//tile_size
    bins=[[] for _ in range(cols*rows)]
    budget=refs=valid=0
    for tri in triangles:
        if not isinstance(tri,dict) or set(tri)!={"vertices","rgb"}:
            raise ValueError("Invalid raster triangle")
        vertices=tri["vertices"];color=_color(tri["rgb"])
        if (not isinstance(vertices,(list,tuple)) or len(vertices)!=3 or any(
            not isinstance(v,(list,tuple)) or len(v)!=3 or any(type(q) is not int for q in v)
            or abs(v[0])>32768 or abs(v[1])>32768 or not 0<=v[2]<=65535 for v in vertices)):
            raise ValueError("Invalid raster vertex")
        a,b,c=map(tuple,vertices);area=_edge(a,b,c[0],c[1])
        if not area:continue
        if area<0:b,c=c,b;area=-area
        valid+=1
        x0=max(0,(min(a[0],b[0],c[0])+7)//16);x1=min(width-1,(max(a[0],b[0],c[0])-8)//16)
        y0=max(0,(min(a[1],b[1],c[1])+7)//16);y1=min(height-1,(max(a[1],b[1],c[1])-8)//16)
        if x0>x1 or y0>y1:continue
        budget+=(x1-x0+1)*(y1-y0+1)
        tx0,tx1=x0//tile_size,x1//tile_size;ty0,ty1=y0//tile_size,y1//tile_size
        refs+=(tx1-tx0+1)*(ty1-ty0+1)
        if budget>max_candidate_pixels or refs>max_tile_references:raise ValueError("Raster workload budget exceeded")
        record=(a,b,c,area,color,(x0,x1,y0,y1),(_top_left(b,c),_top_left(c,a),_top_left(a,b)))
        for ty in range(ty0,ty1+1):
            for tx in range(tx0,tx1+1):bins[ty*cols+tx].append(record)
    rgb=bytearray(clear*(width*height))
    depth=array("I",[CLEAR_DEPTH])*(width*height)
    if depth.itemsize!=4:raise RuntimeError("32-bit depth array is unavailable")
    tested=covered=writes=0
    for i,items in enumerate(bins):
        if not items:continue
        ty,tx=divmod(i,cols);left=tx*tile_size;top=ty*tile_size
        for a,b,c,area,color,(x0,x1,y0,y1),(tl0,tl1,tl2) in items:
            for y in range(max(top,y0),min(top+tile_size-1,y1)+1):
                py=y*16+8
                for x in range(max(left,x0),min(left+tile_size-1,x1)+1):
                    tested+=1;px=x*16+8
                    w0=_edge(b,c,px,py);w1=_edge(c,a,px,py);w2=_edge(a,b,px,py)
                    if (w0<0 or w0==0 and not tl0 or w1<0 or w1==0 and not tl1 or w2<0 or w2==0 and not tl2):continue
                    covered+=1
                    z=(w0*a[2]+w1*b[2]+w2*c[2])//area
                    idx=y*width+x
                    if z>=depth[idx]:continue
                    depth[idx]=z;rgb[3*idx:3*idx+3]=color;writes+=1
    if sys.byteorder!="little":depth.byteswap()
    return RasterResult(width,height,bytes(rgb),depth.tobytes(),tested,covered,writes,refs,valid)
