"""Original CPU reference for a bounded, tiled fixed-point raster pipeline.

Screen coordinates are signed 1/16-pixel units; depth is uint16 (smaller is
nearer), color is flat or interpolated vertex RGB8. Pixel centers, top-left coverage, and integer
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
                    max_candidate_pixels=8_000_000,max_tile_references=65536,depth_only=False):
    """Rasterize flat or vertex RGB8 triangles; optionally return depth only.

    Vertex colors use screen-space integer barycentric interpolation, not
    perspective-correct texture sampling. Depth-only still validates all
    colors and geometry and returns an empty RGB buffer.
    """
    if (type(depth_only) is not bool or type(width) is not int or type(height) is not int or not 1<=width<=512 or not 1<=height<=512
        or type(tile_size) is not int or tile_size not in (4,8,16,32)
        or type(max_candidate_pixels) is not int or not 1<=max_candidate_pixels<=16_000_000
        or type(max_tile_references) is not int or not 1<=max_tile_references<=131072
        or not isinstance(triangles,(list,tuple)) or len(triangles)>256):
        raise ValueError("Invalid raster workload budget")
    clear=_color(background);cols=(width+tile_size-1)//tile_size;rows=(height+tile_size-1)//tile_size
    bins={} # allocate only occupied tile lists
    budget=refs=valid=0
    for tri in triangles:
        if not isinstance(tri,dict) or len(tri)!=2 or set(tri) not in ({"vertices","rgb"},{"vertices","vertex_rgb"}):
            raise ValueError("Invalid raster triangle")
        vertices=tri["vertices"]
        if "rgb" in tri:color=_color(tri["rgb"]);gradient=None
        else:
            rgb=tri["vertex_rgb"]
            if not isinstance(rgb,(tuple,list)) or len(rgb)!=3:raise ValueError("Invalid raster vertex RGB")
            gradient=tuple(_color(row) for row in rgb);color=None
        if (not isinstance(vertices,(list,tuple)) or len(vertices)!=3 or any(
            not isinstance(v,(list,tuple)) or len(v)!=3 or any(type(q) is not int for q in v)
            or not -32768<=v[0]<=32768 or not -32768<=v[1]<=32768 or not 0<=v[2]<=65535 for v in vertices)):
            raise ValueError("Invalid raster vertex")
        a,b,c=map(tuple,vertices);area=_edge(a,b,c[0],c[1])
        if not area:continue
        if area<0:
            b,c=c,b;area=-area
            if gradient is not None:gradient=(gradient[0],gradient[2],gradient[1])
        valid+=1
        x0=max(0,(min(a[0],b[0],c[0])+7)//16);x1=min(width-1,(max(a[0],b[0],c[0])-8)//16)
        y0=max(0,(min(a[1],b[1],c[1])+7)//16);y1=min(height-1,(max(a[1],b[1],c[1])-8)//16)
        if x0>x1 or y0>y1:continue
        budget+=(x1-x0+1)*(y1-y0+1)
        tx0,tx1=x0//tile_size,x1//tile_size;ty0,ty1=y0//tile_size,y1//tile_size
        refs+=(tx1-tx0+1)*(ty1-ty0+1)
        if budget>max_candidate_pixels or refs>max_tile_references:raise ValueError("Raster workload budget exceeded")
        record=(a,b,c,area,color,gradient,(x0,x1,y0,y1),(_top_left(b,c),_top_left(c,a),_top_left(a,b)))
        for ty in range(ty0,ty1+1):
            for tx in range(tx0,tx1+1):bins.setdefault(ty*cols+tx,[]).append(record)
    rgb=bytearray() if depth_only else bytearray(clear*(width*height))
    depth=array("I",[CLEAR_DEPTH])*(width*height)
    if depth.itemsize!=4:raise RuntimeError("32-bit depth array is unavailable")
    tested=covered=writes=0
    for i in sorted(bins):
        items=bins[i]
        ty,tx=divmod(i,cols);left=tx*tile_size;top=ty*tile_size
        for a,b,c,area,color,gradient,(x0,x1,y0,y1),(tl0,tl1,tl2) in items:
            xs=max(left,x0);xe=min(left+tile_size-1,x1)
            ys=max(top,y0);ye=min(top+tile_size-1,y1)
            px=xs*16+8;py=ys*16+8
            row0=_edge(b,c,px,py);row1=_edge(c,a,px,py);row2=_edge(a,b,px,py)
            dx0=(b[1]-c[1])*16;dx1=(c[1]-a[1])*16;dx2=(a[1]-b[1])*16
            dy0=(c[0]-b[0])*16;dy1=(a[0]-c[0])*16;dy2=(b[0]-a[0])*16
            for y in range(ys,ye+1):
                w0,w1,w2=row0,row1,row2
                row0+=dy0;row1+=dy1;row2+=dy2
                tested+=xe-xs+1
                idx=y*width+xs
                for x in range(xs,xe+1):
                    if (w0>0 or w0==0 and tl0) and (w1>0 or w1==0 and tl1) and (w2>0 or w2==0 and tl2):
                        covered+=1
                        z=(w0*a[2]+w1*b[2]+w2*c[2])//area
                        if z<depth[idx]:
                            depth[idx]=z;writes+=1
                            if not depth_only:
                                if gradient is None:rgb[3*idx:3*idx+3]=color
                                else:
                                    g0,g1,g2=gradient
                                    rgb[3*idx:3*idx+3]=bytes((w0*g0[j]+w1*g1[j]+w2*g2[j])//area for j in range(3))
                    w0+=dx0;w1+=dx1;w2+=dx2;idx+=1
    if sys.byteorder!="little":depth.byteswap()
    return RasterResult(width,height,bytes(rgb),depth.tobytes(),tested,covered,writes,refs,valid)
