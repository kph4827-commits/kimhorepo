"""Articulated fighter sprite with independent leg and arm positions."""
from PIL import Image,ImageDraw
from .transform import sprite
from .footwork import footwork
from .arm_ik import solve_arm
from .leg_ik import solve_leg

def front_arm(t,reach=35,ik=False):
    """Return local shoulder, elbow, fist using the same geometry as the sprite."""
    bx,by=footwork(t,stride=12)["body"]
    cx=90+bx
    shoulder=(cx+15,72+by)
    fist=(min(170,cx+reach),70+by)
    if ik:
        arm=solve_arm(shoulder,fist,bend=-1)
        return arm.shoulder,arm.elbow,arm.hand
    return shoulder,(cx+28,85+by),fist

def fighter_fist_center(x,y,t,scale=1,direction=1,reach=35,ik=False):
    """Project the sprite's fist center into the pre-camera frame."""
    if scale<=0 or direction not in (-1,1):raise ValueError("Invalid fighter")
    _,_,(fx,fy)=front_arm(t,reach,ik)
    if direction==-1:fx=179-fx
    side=max(1,round(180*scale))
    factor=side/180
    left=round(x-side/2);top=round(y-70*scale-side/2)
    return (left+fx*factor,top+fy*factor)

def pose_fighter(frame,x,y,t,scale=1,direction=1,reach=35,color=(45,125,210), *, ik=False):
    if scale<=0 or direction not in (-1,1):raise ValueError("Invalid fighter")
    im=Image.new("RGBA",(180,180));d=ImageDraw.Draw(im)
    ink=(22,25,38);skin=(239,190,151)
    gait=footwork(t,stride=12)
    bx,by=gait["body"]
    cx=90+bx;hip=112+by
    def limb(points,w,c):
        d.line(points,fill=ink,width=w+4,joint="curve")
        d.line(points,fill=c,width=w,joint="curve")
    for sign,key in [(-1,"left"),(1,"right")]:
        dx,dy=gait[key]
        foot=(90+sign*23+dx,160+dy)
        if ik:
            leg=solve_leg((cx,hip),foot,bend=sign,ground_y=160)
            foot=leg.ankle
            limb([leg.hip,leg.knee,leg.ankle],15,color)
        else:
            limb([(cx,hip),(cx+sign*16+dx*.4,136+dy*.5),foot],15,color)
        d.ellipse((foot[0]-9,foot[1]-4,foot[0]+9,foot[1]+5),fill=ink)
    d.polygon([(cx-18,65+by),(cx+18,65+by),(cx+12,hip),(cx-12,hip)],fill=color,outline=ink,width=3)
    limb([(cx-15,72+by),(cx-32,90+by),(cx-35,68+by)],12,color)
    shoulder,elbow,fist=front_arm(t,reach,ik)
    limb([shoulder,elbow,fist],12,color)
    d.ellipse((fist[0]-7,fist[1]-7,fist[0]+7,fist[1]+7),fill=skin,outline=ink,width=2)
    d.ellipse((cx-18,27+by,cx+18,65+by),fill=skin,outline=ink,width=3)
    d.polygon([(cx-20,45+by),(cx-23,23+by),(cx-9,28+by),(cx-3,12+by),(cx+7,27+by),(cx+21,18+by),(cx+20,45+by),(cx+8,34+by),(cx-5,44+by)],fill=ink)
    d.line((cx+5,47+by,cx+14,45+by),fill=ink,width=3)
    if direction==-1:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return sprite(frame,im,x,y-70*scale,scale)
