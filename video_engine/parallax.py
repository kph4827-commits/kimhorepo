"""Looping multilayer parallax for side-scrolling scenes."""
from PIL import Image

def parallax(size,layers,camera_x):
    out=Image.new("RGBA",size)
    for image,depth in layers:
        im=image.convert("RGBA")
        offset=round(camera_x*depth)%im.width
        for x in range(-offset,size[0],im.width):
            out.alpha_composite(im,(x,0))
    return out
