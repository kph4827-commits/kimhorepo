"""Trusted local native CPU backend for Kimho motion-index commands.

Build the adjacent C99 source using a system compiler. This adapter never
downloads or compiles code itself. Supply only a trusted shared-library path.
It implements the previous submit(command)->bytes ABI, retaining exact
reference verification through iter_motion_gpu_buffers.
"""
import ctypes
from pathlib import Path


class NativeMotionBackend:
    def __init__(self, library_path):
        self._library = ctypes.CDLL(str(Path(library_path).resolve(strict=True)))
        self._kernel = self._library.kimho_motion_frame_indices_v1
        self._kernel.argtypes = (
            ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_size_t)
        self._kernel.restype = ctypes.c_int
        # Older shared libraries keep supporting single commands.
        self._batch_kernel = getattr(self._library, "kimho_motion_batch_v1", None)
        if self._batch_kernel is not None:
            self._batch_kernel.argtypes = (
                ctypes.POINTER(ctypes.c_uint32), ctypes.c_size_t,
                ctypes.POINTER(ctypes.c_uint32), ctypes.c_size_t,
                ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t)
            self._batch_kernel.restype = ctypes.c_int

    @staticmethod
    def _normalize(command, *, min_frames=2):
        if (not isinstance(command, dict) or type(command.get("schema_version")) is not int
                or command["schema_version"] != 1
                or command.get("kernel") != "kimho_motion_frame_u32le_v1"):
            raise ValueError("Invalid motion native command")
        frames, offsets = command.get("frames"), command.get("offsets")
        workgroup, groups = command.get("workgroup_size"), command.get("group_counts")
        cast = command.get("character_ids")
        if (min_frames not in (1,2) or type(frames) is not int or not min_frames <= frames <= 24
                or not isinstance(offsets, list) or not 1 <= len(offsets) <= 128
                or any(type(v) is not int or not 0 <= v <= 100001-frames for v in offsets)
                or not isinstance(cast, list) or len(cast) != len(offsets)
                or any(type(v) is not str or not 1<=len(v)<=256 for v in cast)
                or len(set(cast)) != len(cast)
                or not isinstance(workgroup, list) or len(workgroup) != 3
                or any(type(v) is not int for v in workgroup)
                or workgroup[0] not in (4,8,16,32,64,128,256) or workgroup[1:] != [1,1]
                or not isinstance(groups, list) or len(groups) != 3
                or any(type(v) is not int for v in groups) or groups[1:] != [1,1]):
            raise ValueError("Invalid motion native shape")
        active = len(offsets) * frames
        lanes = workgroup[0]
        if (groups[0] != (active+lanes-1)//lanes
                or type(command.get("active_invocations")) is not int
                or command["active_invocations"] != active
                or type(command.get("output_bytes")) is not int
                or command["output_bytes"] != active*4):
            raise ValueError("Invalid motion native output bounds")
        return offsets, frames, lanes, groups[0], active*4

    def __call__(self, command):
        offsets, frames, lanes, groups, size = self._normalize(command)
        source = (ctypes.c_uint32 * len(offsets))(*offsets)
        output = (ctypes.c_uint8 * size)()
        status = self._kernel(source, len(offsets), frames, lanes, groups, output, len(output))
        if status != 0:
            raise ValueError("Native motion kernel rejected command: " + str(status))
        return bytes(output)

    def submit_batch(self, commands):
        """One native call for up to 256 validated, independent commands."""
        if self._batch_kernel is None:
            raise NotImplementedError("Native motion library has no batch ABI")
        if not isinstance(commands,(tuple,list)) or not 1<=len(commands)<=256:
            raise ValueError("Invalid native motion batch size")
        offsets,descriptors,sizes=[],[],[]
        total=0
        for cmd in commands:
            row,frames,lanes,groups,size=self._normalize(cmd)
            offsets.extend(row)
            descriptors.extend((len(row),frames,lanes,groups))
            sizes.append(size)
            total+=size
        source=(ctypes.c_uint32*len(offsets))(*offsets)
        desc=(ctypes.c_uint32*len(descriptors))(*descriptors)
        output=(ctypes.c_uint8*total)()
        status=self._batch_kernel(source,len(offsets),desc,len(descriptors),output,total)
        if status!=0:
            raise ValueError("Native motion batch rejected: "+str(status))
        raw=bytes(output)
        result=[]
        start=0
        for size in sizes:
            result.append(raw[start:start+size])
            start+=size
        return result
