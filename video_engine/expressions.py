"""Procedural facial expression overlay for original 2D characters."""
from PIL import ImageDraw

def face(frame,center,radius,expression="neutral",blink=0,mouth_open=0):
    if radius<=0:raise ValueError("Positive radius required")
    out=frame.convert("RGBA")
    d=ImageDraw.Draw(out)
    x,y=center;r=radius
    d.ellipse((x-r,y-r,x+r,y+r),fill=(245,202,166,255),outline=(65,40,35,255),width=2)
    eye=max(1,r*.12*(1-max(0,min(1,blink))))
    for dx in (-.35,.35):
        cx=x+dx*r
        d.ellipse((cx-r*.1,y-r*.18-eye,cx+r*.1,y-r*.18+eye),fill=(30,35,45,255))
    if mouth_open>0:
        h=r*.2*min(1,mouth_open)
        d.ellipse((x-r*.2,y+r*.35-h,x+r*.2,y+r*.35+h),fill=(95,35,45,255))
    elif expression=="happy":
        d.arc((x-r*.25,y+r*.12,x+r*.25,y+r*.48),0,180,fill=(80,35,40,255),width=2)
    else:
        d.line((x-r*.2,y+r*.35,x+r*.2,y+r*.35),fill=(80,35,40,255),width=2)
    return out
