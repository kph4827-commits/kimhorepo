from PIL import ImageFilter,ImageOps

def sharpen(frame,radius=2,percent=120,threshold=3):
    rgba=frame.convert("RGBA")
    rgb=rgba.convert("RGB").filter(ImageFilter.UnsharpMask(radius,percent,threshold))
    rgb.putalpha(rgba.getchannel("A"))
    return rgb

def grayscale(frame):
    rgba=frame.convert("RGBA")
    out=ImageOps.grayscale(rgba).convert("RGBA")
    out.putalpha(rgba.getchannel("A"))
    return out

def denoise(frame,size=3):
    if size<3 or size%2==0:raise ValueError("odd size >=3 required")
    rgba=frame.convert("RGBA")
    out=rgba.convert("RGB").filter(ImageFilter.MedianFilter(size))
    out.putalpha(rgba.getchannel("A"))
    return out
