"""2D hierarchical skeletal pose and two-bone inverse kinematics."""
from dataclasses import dataclass
from math import sin,cos,atan2,acos,hypot,radians,degrees

@dataclass(frozen=True)
class Bone:
    name:str
    parent:str|None
    length:float
    angle:float=0

def pose(bones,origin=(0,0),angles=None):
    angles=angles or {}
    result={}
    for bone in bones:
        if bone.name in result or bone.length<0:raise ValueError("Invalid bone")
        if bone.parent is None:x,y=origin; base=0
        else:
            _,(x,y),base=result[bone.parent]
        a=base+radians(angles.get(bone.name,bone.angle))
        result[bone.name]=((x,y),(x+bone.length*cos(a),y+bone.length*sin(a)),a)
    return result

def two_bone_ik(target,l1,l2,bend=1):
    if min(l1,l2)<=0:raise ValueError("Positive lengths required")
    x,y=target
    d=max(abs(l1-l2),min(l1+l2,hypot(x,y)))
    c=max(-1,min(1,(d*d-l1*l1-l2*l2)/(2*l1*l2)))
    elbow=acos(c)*(1 if bend>=0 else -1)
    shoulder=atan2(y,x)-atan2(l2*sin(elbow),l1+l2*cos(elbow))
    return degrees(shoulder),degrees(elbow)
