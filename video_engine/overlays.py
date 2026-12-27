"""Reusable title and subtitle overlays."""
from PIL import Image, ImageDraw, ImageFont

def subtitle(frame,text,font_path=None,size=32,margin=24):
    frame=frame.convert("RGBA")
    layer=Image.new("RGBA",frame.size)
    draw=ImageDraw.Draw(layer)
    font=ImageFont.truetype(font_path,size) if font_path else ImageFont.load_default(size=size)
    box=draw.multiline_textbbox((0,0),text,font=font,stroke_width=1,align="center")
    w,h=box[2]-box[0],box[3]-box[1]
    x=(frame.width-w)/2-box[0]
    y=frame.height-margin-h-box[1]
    draw.rounded_rectangle((x+box[0]-8,y+box[1]-6,x+box[2]+8,y+box[3]+6),radius=6,fill=(0,0,0,160))
    draw.multiline_text((x,y),text,font=font,fill="white",stroke_width=1,stroke_fill="black",align="center")
    return Image.alpha_composite(frame,layer)
