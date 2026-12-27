"""Conservative local disk estimate for checkpoint rendering and staged output."""
from dataclasses import dataclass
from pathlib import Path
import shutil
from .checkpoint_storage import InsufficientDiskSpace

@dataclass(frozen=True)
class RenderDiskBudget:
    cache_required: int
    output_required: int
    reserve_bytes: int
    cache_free: int
    output_free: int
    same_volume: bool

    @property
    def sufficient(self):
        if self.same_volume:
            return min(self.cache_free,self.output_free)>=self.cache_required+self.output_required+self.reserve_bytes
        return self.cache_free>=self.cache_required+self.reserve_bytes and self.output_free>=self.output_required+self.reserve_bytes

def estimate_render_disk(cache_path,destination,*,missing_frame_bytes,output_estimate_bytes,reserve_bytes=32*1024**2):
    """Estimate 2x new raw payload + 64 KiB DB overhead + staged MP4 allowance.

    Free existing DB pages are ignored conservatively. Same-device estimates
    add both budgets so space cannot be counted twice. This is a preflight,
    not an output quota or guarantee against concurrent disk consumption.
    """
    if any(type(n) is not int or n<0 for n in (missing_frame_bytes,output_estimate_bytes,reserve_bytes)):
        raise ValueError("Invalid disk-budget amount")
    cache=Path(cache_path).resolve().parent
    output=Path(destination).resolve().parent
    return RenderDiskBudget(2*missing_frame_bytes+65536,output_estimate_bytes,reserve_bytes,
             shutil.disk_usage(cache).free,shutil.disk_usage(output).free,
             cache.stat().st_dev==output.stat().st_dev)

def require_render_disk(*args,**kwargs):
    budget=estimate_render_disk(*args,**kwargs)
    if not budget.sufficient:raise InsufficientDiskSpace("Insufficient estimated render disk space")
    return budget
