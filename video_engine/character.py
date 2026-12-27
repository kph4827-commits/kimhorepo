"""Stable character appearance settings and asset-based sprites."""
from dataclasses import dataclass
from PIL import Image
from .transform import sprite

@dataclass(frozen=True)
class Character:
    name:str
    asset:str
    scale:float=1
    def __post_init__(self):
        if not self.name or not self.asset or self.scale<=0:raise ValueError("Invalid character")

def load_character(character):
    with Image.open(character.asset) as im:return im.convert("RGBA")

def draw_character(frame,character,asset,x,y,angle=0,facing=1):
    if facing not in (-1,1):raise ValueError("Invalid facing")
    if facing==-1:asset=asset.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return sprite(frame,asset,x,y,character.scale,angle)
