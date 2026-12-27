"""Original stylized articulated fighter, drawn in local coordinates."""
from PIL import Image,ImageDraw
from .transform import sprite

def anime_fighter(frame,x,y,scale=1,direction=1,reach=35,color=(45,125,210)):
    if direction not in (-1,1) or scale<=0:raise ValueError("Invalid fighter")
    im=Image.new("RGBA",(160,160));d=ImageDraw.Draw(im)
    ink=(22,25,38,255);skin=(239,190,151,255)
    def limb(points,w,fill):
        d.line(points,fill=ink,width=w+4,joint="curve")
        d.line(points,fill=fill,width=w,joint="curve")
    limb([(80,100),(62,119),(51,146)],14,color)
    limb([(80,100),(98,121),(110,146)],14,color)
    d.polygon([(63,60),(97,60),(92,105),(68,105)],fill=color,outline=ink,width=3)
    d.polygon([(64,63),(78,70),(69,99)],fill=tuple(min(255,c+40) for c in color))
    limb([(66,67),(48,84),(43,67)],12,color)
    limb([(94,67),(105,77),(min(150,85+reach),65)],12,color)
    d.ellipse((min(150,85+reach)-6,59,min(150,85+reach)+6,71),fill=skin,outline=ink,width=2)
    d.ellipse((63,25,98,62),fill=skin,outline=ink,width=3)
    d.polygon([(61,42),(58,24),(70,28),(76,13),(85,25),(99,18),(103,43),(90,33),(79,44),(72,35)],fill=ink)
    d.line((85,44,95,42),fill=ink,width=3)
    d.line((87,53,95,53),fill=ink,width=2)
    if direction==-1:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return sprite(frame,im,x,y-66*scale,scale)
