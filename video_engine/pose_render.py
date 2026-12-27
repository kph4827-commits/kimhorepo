"""Layered articulated character rendering with cel-style shading."""
from PIL import Image,ImageDraw

def render_pose(size,joints,color=(80,160,240,255),width=12,background=(0,0,0,0)):
    out=Image.new("RGBA",size,background)
    d=ImageDraw.Draw(out)
    shade=tuple(round(c*.55) for c in color[:3])+(color[3],)
    for start,end,_ in joints.values():
        d.line((start,end),fill=shade,width=width+4)
        d.line((start,end),fill=color,width=width)
        x,y=end
        r=width/2
        d.ellipse((x-r,y-r,x+r,y+r),fill=color)
    return out
