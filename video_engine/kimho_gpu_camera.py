"""Original pinhole camera-space clip and projection for Kimho raster v1.

Camera looks along +Z, +Y is up. Clip against six frustum planes before
projecting; screen Y points down. Depth is mapped monotonically to uint16
using perspective z/w. Vertex color interpolation during clipping is linear
in camera space; raster interpolation remains screen-space, not perspective-
correct. No model/view transform, textures, or physical GPU execution.
"""
from dataclasses import dataclass
from math import isfinite, radians, tan

@dataclass(frozen=True,slots=True)
class ProjectionResult:
    triangles:tuple
    input_triangles:int
    culled_triangles:int
    clipped_triangles:int

def _number(v):
    return type(v) in (int,float) and -1_000_000<=v<=1_000_000 and isfinite(v)

def _rgb(row):
    if not isinstance(row,(tuple,list)) or len(row)!=3 or any(type(v) is not int or not 0<=v<=255 for v in row):
        raise ValueError("Invalid camera RGB")
    return tuple(row)

def _clip(poly,plane):
    if not poly:return poly
    result=[];a=poly[-1];da=plane(a)
    for b in poly:
        db=plane(b)
        if (da>=0)!=(db>=0):
            t=da/(da-db)
            point=tuple(x+(y-x)*t for x,y in zip(a,b))
            # Avoid duplicated vertices when crossing exactly at a plane.
            if not result or point!=result[-1]:result.append(point)
        if db>=0 and (not result or b!=result[-1]):result.append(b)
        a,da=b,db
    if len(result)>1 and result[0]==result[-1]:result.pop()
    return result

def project_camera_triangles(triangles,width,height,*,fov_y=60.0,near=0.1,far=100.0,max_output_triangles=256):
    """Return raster-compatible screen triangles, safely clipped and bounded."""
    if (type(width) is not int or type(height) is not int or not 1<=width<=512 or not 1<=height<=512
        or not _number(fov_y) or not 10<=fov_y<=150
        or not _number(near) or not _number(far) or not 0.0001<=near<far or far/near>1e8
        or type(max_output_triangles) is not int or not 1<=max_output_triangles<=256
        or not isinstance(triangles,(tuple,list)) or len(triangles)>256):
        raise ValueError("Invalid camera projection budget")
    # Prevalidate all triangles before clipping.
    prepared=[]
    for tr in triangles:
        if not isinstance(tr,dict) or len(tr)!=2 or set(tr) not in ({"vertices","rgb"},{"vertices","vertex_rgb"}):
            raise ValueError("Invalid camera triangle")
        vv=tr["vertices"]
        if (not isinstance(vv,(tuple,list)) or len(vv)!=3 or any(
            not isinstance(v,(tuple,list)) or len(v)!=3 or not all(_number(x) for x in v) for v in vv)):
            raise ValueError("Invalid camera vertex")
        if "rgb" in tr:color=_rgb(tr["rgb"]);colors=(color,)*3;flat=True
        else:
            colors=tr["vertex_rgb"]
            if not isinstance(colors,(tuple,list)) or len(colors)!=3:raise ValueError("Invalid camera vertex colors")
            colors=tuple(_rgb(c) for c in colors);flat=False
        prepared.append((tuple(tuple(map(float,v))+tuple(map(float,c)) for v,c in zip(vv,colors)),flat,colors[0]))
    vy=tan(radians(fov_y)/2);vx=vy*width/height
    planes=(lambda p:p[2]-near,lambda p:far-p[2],
            lambda p:p[0]+p[2]*vx,lambda p:p[2]*vx-p[0],
            lambda p:p[1]+p[2]*vy,lambda p:p[2]*vy-p[1])
    out=[];culled=clipped=0
    for vertices,flat,color in prepared:
        poly=list(vertices)
        for plane in planes:
            poly=_clip(poly,plane)
            if len(poly)<3:break
        if len(poly)<3:culled+=1;continue
        if tuple(poly)!=vertices:clipped+=1
        projected=[];rgb=[]
        for x,y,z,r,g,b in poly:
            # Clipping arithmetic can have a tiny roundoff at the near plane.
            z=max(near,min(far,z))
            sx=max(0,min(width*16,round((0.5+x/(2*z*vx))*width*16)))
            sy=max(0,min(height*16,round((0.5-y/(2*z*vy))*height*16)))
            depth=max(0,min(65535,round((far/(far-near))*(1-near/z)*65535)))
            projected.append((sx,sy,depth));rgb.append(tuple(max(0,min(255,round(v))) for v in (r,g,b)))
        for i in range(1,len(projected)-1):
            a,b,c=(projected[0],projected[i],projected[i+1])
            if (b[0]-a[0])*(c[1]-a[1])==(b[1]-a[1])*(c[0]-a[0]):continue
            if len(out)>=max_output_triangles:raise ValueError("Camera output triangle budget exceeded")
            tr={"vertices":[a,b,c]}
            if flat:tr["rgb"]=color
            else:tr["vertex_rgb"]=[rgb[0],rgb[i],rgb[i+1]]
            out.append(tr)
    return ProjectionResult(tuple(out),len(prepared),culled,clipped)
