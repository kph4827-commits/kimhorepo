"""Lightweight non-overlapping block luminance structural comparison."""
import numpy as np
from math import isfinite

def block_luma_ssim(reference,actual,block=8):
    """Area-weighted SSIM-formula average on nonoverlapping luma blocks.

    This differs from conventional Gaussian-window SSIM and is not a
    standardized perceptual-quality score. Partial edge blocks are retained.
    """
    if reference.size!=actual.size:raise ValueError("Frame size mismatch")
    if type(block) is not int or block<1:raise ValueError("Invalid block size")
    a=np.asarray(reference if reference.mode=="L" else reference.convert("L"),dtype=np.uint8)
    b=np.asarray(actual if actual.mode=="L" else actual.convert("L"),dtype=np.uint8)
    h,w=a.shape
    if h*w<1:raise ValueError("Empty frame")
    if np.array_equal(a,b):return 1.
    a=a.astype(np.float64);b=b.astype(np.float64)
    c1=(.01*255)**2;c2=(.03*255)**2
    total=0.
    # Four groups vectorize the equal-sized blocks, including partial edges.
    for y0,y1,bh in ((0,h-h%block,block),(h-h%block,h,h%block)):
        if bh==0 or y1<=y0:continue
        for x0,x1,bw in ((0,w-w%block,block),(w-w%block,w,w%block)):
            if bw==0 or x1<=x0:continue
            aa=a[y0:y1,x0:x1].reshape((y1-y0)//bh,bh,(x1-x0)//bw,bw).transpose(0,2,1,3)
            bb=b[y0:y1,x0:x1].reshape((y1-y0)//bh,bh,(x1-x0)//bw,bw).transpose(0,2,1,3)
            ma=aa.mean(axis=(2,3));mb=bb.mean(axis=(2,3))
            da=aa-ma[:,:,None,None];db=bb-mb[:,:,None,None]
            # Contract the last axes directly: no full-size square/product temporaries.
            area=bh*bw
            va=np.einsum("...ij,...ij->...",da,da)/area
            vb=np.einsum("...ij,...ij->...",db,db)/area
            cov=np.einsum("...ij,...ij->...",da,db)/area
            scores=((2*ma*mb+c1)*(2*cov+c2))/((ma*ma+mb*mb+c1)*(va+vb+c2))
            total+=float(scores.sum())*bh*bw
    return max(-1.,min(1.,total/(h*w)))

def source_quality_gate(report,*,min_block_ssim=.9,max_mae=8.,max_frame_mae=None,min_frame_block_ssim=None,min_psnr_db=None):
    if not isfinite(min_block_ssim) or not -1<=min_block_ssim<=1:
        raise ValueError("Invalid SSIM threshold")
    if not isfinite(max_mae) or not 0<=max_mae<=255:
        raise ValueError("Invalid MAE threshold")
    reasons=[]
    if report["block_luma_ssim"]<min_block_ssim:reasons.append("low_block_similarity")
    if report["mae"]>max_mae:reasons.append("high_rgb_error")
    if max_frame_mae is not None:
        if not isfinite(max_frame_mae) or not 0<=max_frame_mae<=255:
            raise ValueError("Invalid per-frame MAE threshold")
        if report["worst_frame_mae"]>max_frame_mae:reasons.append("high_worst_frame_error")
    if min_frame_block_ssim is not None:
        if not isfinite(min_frame_block_ssim) or not -1<=min_frame_block_ssim<=1:
            raise ValueError("Invalid per-frame SSIM threshold")
        if report["worst_frame_block_ssim"]<min_frame_block_ssim:reasons.append("low_worst_frame_similarity")
    if min_psnr_db is not None:
        if type(min_psnr_db) not in (int,float) or not isfinite(min_psnr_db) or min_psnr_db<0:raise ValueError("Invalid PSNR threshold")
        psnr=report.get("psnr_db")
        if psnr is None:
            if report.get("exact") is not True:reasons.append("missing_psnr")
        elif type(psnr) not in (int,float) or not isfinite(psnr) or psnr<min_psnr_db:reasons.append("low_psnr")
    return {"passed":not reasons,"reasons":tuple(reasons)}
