"""Kimho SIMT u32 ALU v1: bounded, bit-exact CPU reference and native C ABI.

An ISA-level prototype, not RTL, a GPU driver, or physical parallel hardware.
Input/output words are uint32; shifts use the low five bits of the count.
Inactive lanes preserve the previous destination value.
"""
from ctypes import CDLL, POINTER, c_uint8, c_uint16, c_uint32, c_int, c_size_t
from pathlib import Path

ISA_VERSION = 1
OPS = ("add","sub","mul","and","or","xor","shl","shr","ult","eq","min","max")
_U32 = 0xffffffff
MAX_LANES = 256

def _prepare(op, a, b, mask, prior):
    if not isinstance(op,str) or op not in OPS:
        raise ValueError("Unknown u32 opcode")
    if not isinstance(a,(tuple,list)) or not 1 <= len(a) <= MAX_LANES:
        raise ValueError("Invalid u32 lane count")
    n=len(a)
    def words(row):
        if not isinstance(row,(list,tuple)) or len(row)!=n or any(type(v) is not int or not 0<=v<=_U32 for v in row):
            raise ValueError("Invalid u32 operands")
        return tuple(row)
    left,right=words(a),words(b)
    mask=(1,)*n if mask is None else mask
    if not isinstance(mask,(list,tuple)) or len(mask)!=n or any(type(v) is not int or v not in (0,1) for v in mask):
        raise ValueError("Invalid u32 active mask")
    old=(0,)*n if prior is None else words(prior)
    return OPS.index(op),left,right,tuple(mask),old

def _lane(op,x,y):
    if op==0:return (x+y)&_U32
    if op==1:return (x-y)&_U32
    if op==2:return (x*y)&_U32
    if op==3:return x&y
    if op==4:return x|y
    if op==5:return x^y
    if op==6:return (x<<(y&31))&_U32
    if op==7:return x>>(y&31)
    if op==8:return int(x<y)
    if op==9:return int(x==y)
    if op==10:return min(x,y)
    return max(x,y)

def execute_u32(op,a,b,*,mask=None,prior=None):
    """Execute one masked vector instruction; return immutable u32 lanes."""
    opcode,left,right,active,old=_prepare(op,a,b,mask,prior)
    return tuple(_lane(opcode,x,y) if m else d for x,y,m,d in zip(left,right,active,old))

class NativeU32Core:
    """Trusted local C99 ABI implementation, synchronous CPU execution."""
    def __init__(self,library):
        self._library=CDLL(str(Path(library).resolve(strict=True)))
        fn=self._library.kimho_u32_execute_v1
        fn.argtypes=[c_uint32,c_uint32,POINTER(c_uint32),POINTER(c_uint32),POINTER(c_uint8),POINTER(c_uint32)]
        fn.restype=c_int
        self._fn=fn

    def __call__(self,op,a,b,*,mask=None,prior=None):
        opcode,left,right,active,old=_prepare(op,a,b,mask,prior)
        n=len(left); words=c_uint32*n
        out=words(*old)
        rc=self._fn(opcode,n,words(*left),words(*right),(c_uint8*n)(*active),out)
        if rc:raise RuntimeError("Native Kimho u32 core rejected validated instruction: "+str(rc))
        return tuple(out)

    def execute_program(self,words,registers,*,mask=None,verify=True):
        """Execute the entire register program in one native ABI call.

        The library must export kimho_u32_program_v1; older ALU-only builds
        remain usable via __call__. Verification compares the CPU reference.
        """
        if type(verify) is not bool:raise ValueError("Invalid verification option")
        decoded,bank,active=_prepare_program(words,registers,mask)
        n=len(active); count=len(decoded)
        fn=self._library.kimho_u32_program_v1
        fn.argtypes=[c_uint32,c_uint32,POINTER(c_uint16),POINTER(c_uint8),POINTER(c_uint32)]
        fn.restype=c_int
        canonical=tuple(encode_instruction(*ins) for ins in decoded)
        encoded=(c_uint16*count)(*canonical)
        buf=(c_uint32*(8*n))(*(v for row in bank for v in row))
        rc=fn(n,count,encoded,(c_uint8*n)(*active),buf)
        if rc:raise RuntimeError("Native Kimho register program rejected validated input: "+str(rc))
        result=tuple(tuple(buf[i*n:(i+1)*n]) for i in range(8))
        if verify and result!=execute_program_u32(canonical,bank,mask=active):
            raise ValueError("Native u32 register program mismatch")
        return result

    def execute_program_selected(self,words,registers,*,output_register=0,mask=None,verify=True):
        """Return only one register using native backward-live instruction slicing.

        This optional ABI validates every instruction, including dead code.
        It requires a library exporting kimho_u32_program_selected_v1.
        """
        if type(output_register) is not int or not 0<=output_register<8 or type(verify) is not bool:
            raise ValueError("Invalid selected register program")
        decoded,bank,active=_prepare_program(words,registers,mask)
        n=len(active);count=len(decoded)
        canonical=tuple(encode_instruction(*ins) for ins in decoded)
        source=(c_uint32*(8*n))(*(v for row in bank for v in row))
        out=(c_uint32*n)()
        encoded=(c_uint16*count)(*canonical); flags=(c_uint8*n)(*active)
        checked=getattr(self._library,"kimho_u32_program_selected_checked_v2",None)
        if checked is not None:
            checked.argtypes=[c_uint32,c_uint32,POINTER(c_uint16),c_size_t,POINTER(c_uint8),c_size_t,
                              POINTER(c_uint32),c_size_t,c_uint32,POINTER(c_uint32),c_size_t]
            checked.restype=c_int
            rc=checked(n,count,encoded,len(encoded),flags,len(flags),source,len(source),output_register,out,len(out))
        else:
            # Legacy trusted local library: the Python-owned buffers have exact lengths.
            fn=self._library.kimho_u32_program_selected_v1
            fn.argtypes=[c_uint32,c_uint32,POINTER(c_uint16),POINTER(c_uint8),POINTER(c_uint32),c_uint32,POINTER(c_uint32)]
            fn.restype=c_int
            rc=fn(n,count,encoded,flags,source,output_register,out)
        if rc:raise RuntimeError("Native selected register program rejected input: "+str(rc))
        result=tuple(out)
        if verify and result!=execute_program_selected_u32(canonical,bank,mask=active,output_register=output_register):
            raise ValueError("Native selected register program mismatch")
        return result

# Minimal independent 16-bit instruction encoding (ISA v1).
# bits 0..3 opcode; 4..6 destination; 7..9 source A; 10..12 source B;
# bits 13..15 reserved (zero). Eight vector registers, no implicit memory.
def encode_instruction(op,dst,src_a,src_b):
    if (not isinstance(op,str) or op not in OPS or
        any(type(i) is not int or not 0<=i<8 for i in (dst,src_a,src_b))):
        raise ValueError("Invalid u32 instruction")
    return OPS.index(op)|(dst<<4)|(src_a<<7)|(src_b<<10)

def decode_instruction(word):
    if type(word) is not int or not 0<=word<8192 or (word&15)>=len(OPS):
        raise ValueError("Invalid u32 instruction word or reserved bits")
    return OPS[word&15],(word>>4)&7,(word>>7)&7,(word>>10)&7

def _prepare_program(words,registers,mask):
    if (not isinstance(words,(tuple,list)) or not 1<=len(words)<=64 or
        not isinstance(registers,(tuple,list)) or len(registers)!=8):
        raise ValueError("Invalid u32 register program")
    decoded=tuple(decode_instruction(w) for w in words)
    # Validate the entire register bank and mask before executing any opcode.
    _,first,_,active,_=_prepare("add",registers[0],registers[0],mask,None)
    bank=[first]
    for row in registers[1:]:
        _,_,source,_,_=_prepare("add",first,row,active,None)
        bank.append(source)
    return decoded,bank,active

def execute_program_u32(words,registers,*,mask=None,executor=execute_u32,verify=True):
    """Execute up to 64 encoded instructions on eight masked lane registers.

    Register reads are snapshotted before writeback, supporting read-after-
    write and destination aliasing across instructions. No external memory,
    jump or branch instructions yet. This is a software ISA simulator.
    """
    if not callable(executor) or type(verify) is not bool:
        raise ValueError("Invalid u32 register program backend")
    decoded,bank,active=_prepare_program(words,registers,mask)
    for op,dst,src_a,src_b in decoded:
        a,b,old=bank[src_a],bank[src_b],bank[dst]
        raw=executor(op,a,b,mask=active,prior=old)
        if (not isinstance(raw,(list,tuple)) or len(raw)!=len(active)
            or any(type(v) is not int or not 0<=v<=_U32 for v in raw)
            or any(not m and v!=d for m,v,d in zip(active,raw,old))):
            raise ValueError("Invalid u32 program writeback")
        raw=tuple(raw)
        if verify and executor is not execute_u32 and raw!=execute_u32(op,a,b,mask=active,prior=old):
            raise ValueError("U32 program backend mismatch")
        bank[dst]=raw
    return tuple(bank)


def execute_program_selected_u32(words,registers,*,output_register=0,mask=None):
    """Return one register with dead instruction elimination on the CPU.

    Validate every encoded instruction and register (including dead operands).
    With one fixed active mask, the prior destination for inactive lanes
    always equals its initial value; a selected write does not depend on an
    earlier dead destination write. CPU software reference, not GPU hardware.
    """
    if type(output_register) is not int or not 0<=output_register<8:
        raise ValueError("Invalid selected register")
    decoded,bank,active=_prepare_program(words,registers,mask)
    live=1<<output_register
    needed=[]
    for op,dst,src_a,src_b in reversed(decoded):
        if live & (1<<dst):
            needed.append((op,dst,src_a,src_b))
            live=(live & ~(1<<dst)) | (1<<src_a) | (1<<src_b)
    for op,dst,src_a,src_b in reversed(needed):
        bank[dst]=execute_u32(op,bank[src_a],bank[src_b],mask=active,prior=bank[dst])
    return bank[output_register]
