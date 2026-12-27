from dataclasses import dataclass
from PIL import Image

@dataclass(frozen=True)
class Layer:
    image:Image.Image
    x:int=0
    y:int=0
    opacity:float=1
    z:int=0

def compose(size,layers,background=(0,0,0,0)):
    out=Image.new("RGBA",size,background)
    for layer in sorted(layers,key=lambda l:l.z):
        im=layer.image.convert("RGBA")
        im.putalpha(im.getchannel("A").point(lambda a:round(a*max(0,min(1,layer.opacity)))))
        out.alpha_composite(im,(layer.x,layer.y))
    return out
