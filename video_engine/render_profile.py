"""Bounded quality presets for local animation rendering."""
from dataclasses import dataclass

@dataclass(frozen=True)
class RenderProfile:
    width:int
    height:int
    fps:int
    supersampling:int
    workers:int

def profile(name="balanced"):
    presets={"preview":RenderProfile(640,360,24,1,2),"balanced":RenderProfile(1280,720,30,2,2),"quality":RenderProfile(1920,1080,60,2,1)}
    if name not in presets:raise ValueError("Unknown profile")
    return presets[name]
