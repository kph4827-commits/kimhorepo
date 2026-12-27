"""Articulated fighter sprite with independent leg and arm positions."""
from PIL import Image,ImageDraw
from math import isfinite
from .transform import sprite
from .footwork import footwork
from .arm_ik import solve_arm
from .leg_ik import solve_leg

def _pose_offsets(lean,guard):
    if not all(isfinite(v) for v in (lean,guard)) or not -1<=lean<=1 or not 0<=guard<=1:
        raise ValueError("Invalid pose controls")
    return 12*lean,10*guard

def front_arm(t,reach=35,ik=False,*,lean=0.,guard=0.):
    """Return local shoulder, elbow, fist using the same geometry as the sprite."""
    bx,by=footwork(t,stride=12)["body"]
    shift,lift=_pose_offsets(lean,guard)
    cx=90+bx+shift
    shoulder=(cx+15,72+by)
    fist=(min(170,cx+reach),70+by-lift)
    if ik:
        arm=solve_arm(shoulder,fist,bend=-1)
        return arm.shoulder,arm.elbow,arm.hand
    return shoulder,(cx+28,85+by),fist

def fighter_fist_center(x,y,t,scale=1,direction=1,reach=35,ik=False,*,lean=0.,guard=0.):
    """Project the sprite's fist center into the pre-camera frame."""
    if scale<=0 or direction not in (-1,1):raise ValueError("Invalid fighter")
    _,_,(fx,fy)=front_arm(t,reach,ik,lean=lean,guard=guard)
    if direction==-1:fx=179-fx
    side=max(1,round(180*scale))
    factor=side/180
    left=round(x-side/2);top=round(y-70*scale-side/2)
    return (left+fx*factor,top+fy*factor)

def fighter_leg_points(t,ik=False,*,feet=None):
    """Shared local leg geometry for the sprite and pre-camera diagnostics."""
    gait=footwork(t,stride=12);bx,by=gait["body"];cx=90+bx;hip=112+by
    result={}
    for sign,key in ((-1,"left"),(1,"right")):
        dx,dy=gait[key] if feet is None else feet[key]
        foot=(90+sign*23+dx,160+dy)
        if ik:
            leg=solve_leg((cx,hip),foot,bend=sign,ground_y=160)
            result[key]=((leg.hip,leg.knee,leg.ankle),leg.clamped)
        else:result[key]=(((cx,hip),(cx+sign*16+dx*.4,136+dy*.5),foot),False)
    return result

def fighter_ankles(x,y,t,scale=1.,direction=1,ik=False,*,feet=None):
    """Project exact FK/IK leg endpoints into the pre-camera sprite frame."""
    if not isfinite(scale) or scale<=0 or direction not in (-1,1):raise ValueError("Invalid fighter")
    side=max(1,round(180*scale));factor=side/180
    left=round(x-side/2);top=round(y-70*scale-side/2)
    result={}
    for key,(points,clamped) in fighter_leg_points(t,ik,feet=feet).items():
        fx,fy=points[-1]
        if direction==-1:fx=179-fx
        result[key]=(left+fx*factor,top+fy*factor,clamped)
    return result

def pose_fighter(frame,x,y,t,scale=1,direction=1,reach=35,color=(45,125,210), *, ik=False,lean=0.,guard=0.,feet=None):
    if scale<=0 or direction not in (-1,1):raise ValueError("Invalid fighter")
    im=Image.new("RGBA",(180,180));d=ImageDraw.Draw(im)
    ink=(22,25,38);skin=(239,190,151)
    gait=footwork(t,stride=12)
    bx,by=gait["body"]
    cx=90+bx;hip=112+by
    shift,lift=_pose_offsets(lean,guard);upper=cx+shift
    def limb(points,w,c):
        d.line(points,fill=ink,width=w+4,joint="curve")
        d.line(points,fill=c,width=w,joint="curve")
    for points,_ in fighter_leg_points(t,ik,feet=feet).values():
        foot=points[-1]
        limb(points,15,color)
        d.ellipse((foot[0]-9,foot[1]-4,foot[0]+9,foot[1]+5),fill=ink)
    d.polygon([(upper-18,65+by),(upper+18,65+by),(cx+12,hip),(cx-12,hip)],fill=color,outline=ink,width=3)
    limb([(upper-15,72+by),(upper-32,90+by),(upper-35,68+by-lift)],12,color)
    shoulder,elbow,fist=front_arm(t,reach,ik,lean=lean,guard=guard)
    limb([shoulder,elbow,fist],12,color)
    d.ellipse((fist[0]-7,fist[1]-7,fist[0]+7,fist[1]+7),fill=skin,outline=ink,width=2)
    d.ellipse((upper-18,27+by,upper+18,65+by),fill=skin,outline=ink,width=3)
    d.polygon([(upper-20,45+by),(upper-23,23+by),(upper-9,28+by),(upper-3,12+by),(upper+7,27+by),(upper+21,18+by),(upper+20,45+by),(upper+8,34+by),(upper-5,44+by)],fill=ink)
    d.line((upper+5,47+by,upper+14,45+by),fill=ink,width=3)
    if direction==-1:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return sprite(frame,im,x,y-70*scale,scale)
