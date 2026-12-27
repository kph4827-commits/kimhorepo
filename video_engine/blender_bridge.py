"""Optional local Blender rendering bridge; no remote service."""
import shutil,subprocess
from pathlib import Path

def render_blend(scene,output,start=1,end=24,timeout=1800):
    exe=shutil.which("blender")
    if not exe:raise RuntimeError("Install Blender and add it to PATH")
    if start<1 or end<start:raise ValueError("Invalid frame range")
    scene=Path(scene).resolve()
    if not scene.is_file() or scene.suffix.lower()!=".blend":raise ValueError("Expected .blend scene")
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    subprocess.run([exe,"-b",str(scene),"-o",str(output/"frame_"),"-F","PNG","-s",str(start),"-e",str(end),"-a"],check=True,timeout=timeout)
    return sorted(output.glob("frame_*.png"))
