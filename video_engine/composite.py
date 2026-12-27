"""Optional Pillow-based compositing helpers for high-quality animation."""
from PIL import Image, ImageEnhance, ImageFilter

def composite(background, layers):
    result = background.convert("RGBA")
    for image, position in layers:
        result.alpha_composite(image.convert("RGBA"), dest=position)
    return result

def supersampled(render, width, height, scale=2):
    if scale not in (1,2,3,4) or min(width,height)<1:
        raise ValueError("Invalid render dimensions or scale")
    frame = render(width*scale,height*scale)
    if frame.size != (width*scale,height*scale):
        raise ValueError("Unexpected render size")
    return frame.convert("RGBA").resize((width,height),Image.Resampling.LANCZOS)

def grade(frame, contrast=1.08, saturation=1.12, sharpness=1.05):
    rgba = frame.convert("RGBA")
    rgb = rgba.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    rgb = ImageEnhance.Color(rgb).enhance(saturation)
    rgb = ImageEnhance.Sharpness(rgb).enhance(sharpness)
    rgb.putalpha(rgba.getchannel("A"))
    return rgb
