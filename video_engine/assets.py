from pathlib import Path
from PIL import Image,ImageOps

def load_image(path,max_pixels=24000000):
    with Image.open(Path(path)) as im:
        if im.width*im.height>max_pixels:raise ValueError("Image too large")
        return ImageOps.exif_transpose(im).convert("RGBA")

def fit_image(image,size,background=(0,0,0,255)):
    out=Image.new("RGBA",size,background)
    src=ImageOps.contain(image.convert("RGBA"),size,Image.Resampling.LANCZOS)
    out.alpha_composite(src,((size[0]-src.width)//2,(size[1]-src.height)//2))
    return out
