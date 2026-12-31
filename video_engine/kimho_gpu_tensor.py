"""Kimho INT8xINT8->INT32 tiled tensor ABI v1, CPU exact reference.

A and B are tightly packed signed int8, row-major; each command contains
a bounded A row block and B column-major block. Output is row-major signed
int32 little endian. No quantization scale or training; no hardware GPU.
"""
from dataclasses import dataclass
from struct import pack_into

TENSOR_VERSION=1

@dataclass(frozen=True,slots=True)
class TensorTile:
    row:int
    column:int
    rows:int
    columns:int
    k:int
    a:bytes
    b_columns:bytes

@dataclass(frozen=True,slots=True)
class TensorResult:
    buffer:bytes
    rows:int
    columns:int
    tile_calls:int
    max_rhs_tile_bytes:int

def reference_tile(tile):
    if (not isinstance(tile,TensorTile) or any(type(v) is not int for v in
        (tile.row,tile.column,tile.rows,tile.columns,tile.k)) or min(tile.row,tile.column)<0
        or not 1<=tile.rows<=32 or not 1<=tile.columns<=32 or not 1<=tile.k<=1024
        or type(tile.a) is not bytes or type(tile.b_columns) is not bytes
        or len(tile.a)!=tile.rows*tile.k or len(tile.b_columns)!=tile.columns*tile.k):
        raise ValueError("Invalid INT8 tensor tile")
    a=memoryview(tile.a).cast("b");b=memoryview(tile.b_columns).cast("b");k=tile.k
    result=bytearray(tile.rows*tile.columns*4)
    for r in range(tile.rows):
        ar=a[r*k:(r+1)*k]
        for c in range(tile.columns):
            bc=b[c*k:(c+1)*k]
            # INT8 range and bounded k guarantee exact signed INT32 sums.
            total=sum(x*y for x,y in zip(ar,bc))
            pack_into("<i",result,(r*tile.columns+c)*4,total)
    return bytes(result)

def matmul_i8(a,b,*,m,k,n,tile_rows=8,tile_columns=8,max_macs=16_000_000,submit_tile=None):
    """Compute bounded tiles, optionally verifying an external backend exactly.

    Each RHS column block is packed once and reused across all A row blocks.
    No full transposed RHS or full intermediate product tensor is allocated.
    External results cannot be partially returned on failure.
    """
    if (any(type(v) is not int for v in (m,k,n,tile_rows,tile_columns,max_macs))
        or not 1<=m<=256 or not 1<=n<=256 or not 1<=k<=1024
        or not 1<=tile_rows<=32 or not 1<=tile_columns<=32 or not 1<=max_macs<=16_000_000
        or m*k*n>max_macs or type(a) is not bytes or type(b) is not bytes
        or len(a)!=m*k or len(b)!=k*n or (submit_tile is not None and not callable(submit_tile))):
        raise ValueError("Invalid INT8 matrix shape or budget")
    out=bytearray(m*n*4);calls=peak=0
    bv=memoryview(b)
    for c in range(0,n,tile_columns):
        nc=min(tile_columns,n-c)
        block=b"".join(bytes(bv[j::n]) for j in range(c,c+nc))
        peak=max(peak,len(block))
        for r in range(0,m,tile_rows):
            nr=min(tile_rows,m-r)
            cmd=TensorTile(r,c,nr,nc,k,a[r*k:(r+nr)*k],block)
            expected=reference_tile(cmd);calls+=1
            actual=expected if submit_tile is None else submit_tile(cmd)
            if type(actual) is not bytes or actual!=expected:raise ValueError("INT8 tensor backend mismatch")
            for j in range(nr):
                start=((r+j)*n+c)*4;src=j*nc*4
                out[start:start+nc*4]=actual[src:src+nc*4]
    return TensorResult(bytes(out),m,n,calls,peak)
