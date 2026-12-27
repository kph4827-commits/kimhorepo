from PIL import Image,ImageDraw,ImageFilter,ImageChops

def ellipse_mask(size,box,feather=0):
    mask=Image.new("L",size)
    ImageDraw.Draw(mask).ellipse(box,fill=255)
    return mask.filter(ImageFilter.GaussianBlur(feather)) if feather>0 else mask

def apply_mask(frame,mask):
    if frame.size!=mask.size:raise ValueError("Mask size mismatch")
    out=frame.convert("RGBA")
    out.putalpha(ImageChops.multiply(out.getchannel("A"),mask.convert("L")))
    return out

def invert_mask(mask):
    return ImageChops.invert(mask.convert("L"))
