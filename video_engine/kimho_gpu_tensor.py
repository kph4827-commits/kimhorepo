"""Kimho INT8xINT8->INT32 tiled tensor ABI v1, CPU exact reference.

A and B are tightly packed signed int8, row-major; each command contains
a bounded A row block and B column-major block. Output is row-major signed
int32 little endian, or explicitly requantized int8. No training or hardware GPU.
"""
from dataclasses import dataclass
from ctypes import CDLL, POINTER, c_char_p, c_uint8, c_uint32, c_size_t, c_int
from pathlib import Path
from struct import pack_into, unpack_from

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
    skipped_tiles:int=0

def _validate_tile(tile):
    if (not isinstance(tile,TensorTile) or any(type(v) is not int for v in
        (tile.row,tile.column,tile.rows,tile.columns,tile.k)) or min(tile.row,tile.column)<0
        or not 1<=tile.rows<=32 or not 1<=tile.columns<=32 or not 1<=tile.k<=1024
        or tile.row>256-tile.rows or tile.column>256-tile.columns
        or type(tile.a) is not bytes or type(tile.b_columns) is not bytes
        or len(tile.a)!=tile.rows*tile.k or len(tile.b_columns)!=tile.columns*tile.k):
        raise ValueError("Invalid INT8 tensor tile")


def reference_tile(tile):
    _validate_tile(tile)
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

class NativeI8TileBackend:
    """Trusted synchronous local C99 tile backend, verified by matmul_i8.

    No automatic downloads/compilation. It consumes exact packed bytes and
    returns signed INT32 little endian bytes. Not a physical GPU backend.
    """
    def __init__(self,library):
        self._library=CDLL(str(Path(library).resolve(strict=True)))
        fn=self._library.kimho_i8_tile_v1
        fn.argtypes=[c_uint32,c_uint32,c_uint32,c_char_p,c_size_t,c_char_p,c_size_t,POINTER(c_uint8),c_size_t]
        fn.restype=c_int;self._fn=fn
    def __call__(self,tile):
        _validate_tile(tile)
        out=(c_uint8*(tile.rows*tile.columns*4))()
        status=self._fn(tile.rows,tile.columns,tile.k,tile.a,len(tile.a),tile.b_columns,len(tile.b_columns),out,len(out))
        if status:raise RuntimeError("Native INT8 tile rejected validated command: "+str(status))
        return bytes(out)

def matmul_i8(a,b,*,m,k,n,tile_rows=8,tile_columns=8,max_macs=16_000_000,submit_tile=None,skip_zero_tiles=False):
    """Compute bounded tiles, optionally verifying an external backend exactly.

    Each RHS column block is packed once and reused across all A row blocks.
    No full transposed RHS or full intermediate product tensor is allocated.
    External results cannot be partially returned on failure. Opt-in zero
    tiles are proven locally and need no backend call; the full logical MAC
    budget still applies. tile_calls counts only executed tiles.
    """
    return _matmul(a,b,m=m,k=k,n=n,tile_rows=tile_rows,tile_columns=tile_columns,
                   max_macs=max_macs,submit_tile=submit_tile,quant=None,skip_zero_tiles=skip_zero_tiles)

def matmul_i8_requantized(a,b,*,m,k,n,shift,bias=None,tile_rows=8,tile_columns=8,
                          max_macs=16_000_000,submit_tile=None,skip_zero_tiles=False):
    """INT8 inference output with per-column INT32 bias and power-of-two scale.

    Round to nearest (ties away from zero), then saturate to signed INT8.
    External tiles still must return verified exact INT32 values; no full
    INT32 output matrix is created. TensorResult.buffer uses signed int8.
    """
    if type(n) is not int or not 1<=n<=256 or type(shift) is not int or not 0<=shift<=31:
        raise ValueError("Invalid requantization shape or shift")
    if bias is None:bias=(0,)*n
    if (not isinstance(bias,(tuple,list)) or len(bias)!=n or
        any(type(v) is not int or not -2**31<=v<2**31 for v in bias)):
        raise ValueError("Invalid requantization bias")
    return _matmul(a,b,m=m,k=k,n=n,tile_rows=tile_rows,tile_columns=tile_columns,
                   max_macs=max_macs,submit_tile=submit_tile,quant=(shift,tuple(bias)),skip_zero_tiles=skip_zero_tiles)

def _requantize(v,shift,half):
    q=(abs(v)+half)>>shift
    if v<0:q=-q
    return max(-128,min(127,q))&255

def _matmul(a,b,*,m,k,n,tile_rows,tile_columns,max_macs,submit_tile,quant,skip_zero_tiles):
    if (type(skip_zero_tiles) is not bool or any(type(v) is not int for v in (m,k,n,tile_rows,tile_columns,max_macs))
        or not 1<=m<=256 or not 1<=n<=256 or not 1<=k<=1024
        or not 1<=tile_rows<=32 or not 1<=tile_columns<=32 or not 1<=max_macs<=16_000_000
        or m*k*n>max_macs or type(a) is not bytes or type(b) is not bytes
        or len(a)!=m*k or len(b)!=k*n or (submit_tile is not None and not callable(submit_tile))):
        raise ValueError("Invalid INT8 matrix shape or budget")
    out=bytearray(m*n*(1 if quant is not None else 4));calls=peak=skipped=0
    av=memoryview(a);bv=memoryview(b)
    if quant is not None:
        shift,bias=quant;half=1<<(shift-1) if shift else 0
        quantized_bias=bytes(_requantize(v,shift,half) for v in bias) if skip_zero_tiles else None
    zero_rows={r for r in range(0,m,tile_rows) if not any(av[r*k:min(r+tile_rows,m)*k])} if skip_zero_tiles else set()
    for c in range(0,n,tile_columns):
        nc=min(tile_columns,n-c)
        block=b"".join(bytes(bv[j::n]) for j in range(c,c+nc))
        peak=max(peak,len(block));zero_rhs=skip_zero_tiles and not any(block)
        for r in range(0,m,tile_rows):
            nr=min(tile_rows,m-r)
            if zero_rhs or r in zero_rows:
                skipped+=1
                if quant is None:continue # pre-zeroed exact INT32 output
                row=quantized_bias[c:c+nc]
                for j in range(nr):
                    start=(r+j)*n+c;out[start:start+nc]=row
                continue
            else:
                cmd=TensorTile(r,c,nr,nc,k,a[r*k:(r+nr)*k],block)
                expected=reference_tile(cmd);calls+=1
                actual=expected if submit_tile is None else submit_tile(cmd)
                if type(actual) is not bytes or actual!=expected:raise ValueError("INT8 tensor backend mismatch")
            if quant is None:
                for j in range(nr):
                    start=((r+j)*n+c)*4;src=j*nc*4
                    out[start:start+nc*4]=actual[src:src+nc*4]
            else:
                for j in range(nr):
                    for t in range(nc):
                        v=unpack_from("<i",actual,(j*nc+t)*4)[0]+bias[c+t]
                        q=(abs(v)+half)>>shift
                        if v<0:q=-q
                        out[(r+j)*n+c+t]=max(-128,min(127,q))&255
    return TensorResult(bytes(out),m,n,calls,peak,skipped)
