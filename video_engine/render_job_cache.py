"""Reusable verified render artifact cache; trusted cache directory required."""
import json,os,tempfile
from pathlib import Path
from .stage_artifact import stage_cache_key,build_stage_cache_manifest,verify_stage_cache

def materialize_render_job(cache_root,version,inputs,renderer):
    """Call renderer(output_path) on a miss; verify and reuse exact bytes on hit.

    A complete directory is published only after rendering and fingerprinting.
    Invalid cached content is rejected, never overwritten or silently reused.
    Concurrent publishers can reuse the winner; caller owns trusted cache root.
    """
    root=Path(cache_root);root.mkdir(parents=True,exist_ok=True)
    key=stage_cache_key("render",version,inputs)
    dest=root/key
    def read():
        if dest.is_symlink() or not dest.is_dir():raise ValueError("Invalid cache directory")
        manifest_path=dest/"manifest.json";artifact=dest/"clip.mp4"
        if manifest_path.is_symlink() or not manifest_path.is_file() or manifest_path.stat().st_size>16384:raise ValueError("Invalid cache manifest")
        manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
        if not verify_stage_cache(artifact,manifest,"render",version,inputs):raise ValueError("Invalid cached render")
        return {"path":artifact,"manifest":manifest,"cache_hit":True}
    if dest.exists() or dest.is_symlink():return read()
    with tempfile.TemporaryDirectory(dir=root) as d:
        staged=Path(d)/"entry";staged.mkdir()
        artifact=staged/"clip.mp4"
        report=renderer(artifact)
        if not isinstance(report,dict) or report.get("status")!="pass":raise ValueError("Render did not succeed")
        manifest=build_stage_cache_manifest(artifact,"render",version,inputs)
        (staged/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        try:os.rename(staged,dest)
        except OSError:
            if dest.exists() or dest.is_symlink():return read()
            raise
    result=read();result["cache_hit"]=False
    return result
