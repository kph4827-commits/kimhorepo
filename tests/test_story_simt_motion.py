import struct
from types import SimpleNamespace
import unittest
import test_story_gpu_motion as fixtures
from video_engine.story_gpu_motion import iter_motion_gpu_commands,iter_motion_gpu_buffers
from video_engine.story_gpu_motion_batch import iter_motion_gpu_batch_buffers
from video_engine.story_gpu_motion_simt import SimtMotionBackend

def add(op,a,b,*,mask,prior):
    assert op=="add"
    return tuple(x+y if m else p for x,y,m,p in zip(a,b,mask,prior))

def dispatch(op,n,operand_at,*,executor,verifier,lanes,max_output_bytes,workers):
    values=[]
    for start in range(0,n,lanes):
        count=min(lanes,n-start);pairs=[operand_at(i) for i in range(start,start+count)]
        a,b=zip(*(pairs+[(0,0)]*(lanes-count)))
        v=executor(op,a,b,mask=(1,)*count+(0,)*(lanes-count),prior=(0,)*lanes)
        values.extend(v[:count])
    groups=(n+lanes-1)//lanes
    return SimpleNamespace(buffer=struct.pack("<"+"I"*n,*values),max_inflight=min(workers,groups),
        plan=SimpleNamespace(invocations=n,lanes=lanes,groups=groups,padded_lanes=groups*lanes-n,output_bytes=n*4))

class StorySimtTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.StoryGpuMotionTests();self.fixture.setUp()
        self.compact=self.fixture.compact;self.plan=self.fixture.f.dispatch

    def test_existing_motion_batch_exact_and_stats(self):
        backend=SimtMotionBackend(add,dispatcher=dispatch,workers=2)
        rows=list(iter_motion_gpu_batch_buffers(self.compact,self.plan,lanes=8,submit_batch=backend.submit_batch,max_batch_jobs=6))
        ref=list(iter_motion_gpu_buffers(self.compact,self.plan,lanes=8))
        self.assertEqual([r["buffer"] for r in rows],[r["buffer"] for r in ref])
        self.assertEqual((backend.last_stats.commands,backend.last_stats.workgroups,backend.last_stats.active_lanes,
                          backend.last_stats.padded_lanes,backend.last_stats.output_bytes),(6,12,72,24,288))

    def test_late_invalid_command_no_dispatch(self):
        called=[]
        def record(*a,**kw):called.append(1);return dispatch(*a,**kw)
        backend=SimtMotionBackend(add,dispatcher=record)
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        with self.assertRaises(ValueError):backend.submit_batch([cmd,dict(cmd,output_bytes=1)])
        self.assertEqual(called,[]);self.assertIsNone(backend.last_stats)
        with self.assertRaisesRegex(ValueError,"budget"):
            SimtMotionBackend(add,dispatcher=record,max_batch_bytes=4).submit_batch([cmd])
        self.assertEqual(called,[])

    def test_outer_verification_rejects_wrong_values(self):
        def corrupt(*a,**kw):
            r=dispatch(*a,**kw);r.buffer=b"\0"*len(r.buffer);return r
        backend=SimtMotionBackend(add,dispatcher=corrupt)
        with self.assertRaisesRegex(ValueError,"backend buffer"):
            list(iter_motion_gpu_batch_buffers(self.compact,self.plan,submit_batch=backend.submit_batch))

    def test_one_frame_tail_and_legacy_native_limit(self):
        from video_engine.story_gpu_motion_native import NativeMotionBackend
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        tail=dict(cmd,frames=1,active_invocations=len(cmd["offsets"]),output_bytes=4*len(cmd["offsets"]),group_counts=[1,1,1])
        with self.assertRaises(ValueError):NativeMotionBackend._normalize(tail)
        backend=SimtMotionBackend(add,dispatcher=dispatch)
        self.assertEqual(backend(tail),struct.pack("<"+"I"*len(tail["offsets"]),*tail["offsets"]))
        self.assertEqual(backend.last_stats.padded_lanes,8-len(tail["offsets"]))

    def test_batch_local_reuse_exact_and_measured(self):
        calls=[]
        def record(*a,**kw):calls.append(1);return dispatch(*a,**kw)
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        backend=SimtMotionBackend(add,dispatcher=record,reuse_identical=True)
        expected=SimtMotionBackend(add,dispatcher=dispatch).submit_batch([cmd]*16)
        got=backend.submit_batch([cmd]*16)
        self.assertEqual(got,expected);self.assertEqual(len(calls),1)
        self.assertIs(got[0],got[-1]);self.assertEqual(backend.last_stats.reused_commands,15)
        self.assertEqual(backend.last_stats.output_bytes,len(got[0])*16)
        backend(cmd);self.assertEqual(len(calls),2)
        print('Batch-local exact reuse: 16 equivalent dispatches -> 1; output bytes unchanged')

    def test_reuse_never_caches_wrong_buffer_or_retains_failed_stats(self):
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8));calls=[]
        def bad(*a,**kw):
            calls.append(1);r=dispatch(*a,**kw);r.buffer=b'\xff'*len(r.buffer);return r
        backend=SimtMotionBackend(add,dispatcher=bad,reuse_identical=True)
        with self.assertRaisesRegex(ValueError,'backend buffer'):backend.submit_batch([cmd,cmd])
        self.assertEqual(len(calls),1);self.assertIsNone(backend.last_stats)
        good=SimtMotionBackend(add,dispatcher=dispatch,reuse_identical=True)
        good(cmd);self.assertIsNotNone(good.last_stats)
        with self.assertRaises(ValueError):good.submit_batch([cmd,dict(cmd,output_bytes=1)])
        self.assertIsNone(good.last_stats)

    def test_prefix_reuse_longest_preserves_order_and_group_keys(self):
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        def resized(frames,lanes=8,offsets=None):
            row=dict(cmd,frames=frames,workgroup_size=[lanes,1,1])
            if offsets is not None:row["offsets"]=offsets
            n=frames*len(row["offsets"])
            return dict(row,active_invocations=n,output_bytes=n*4,group_counts=[(n+lanes-1)//lanes,1,1])
        mixed=[resized(2),resized(12),resized(1),resized(6),resized(6,4),resized(2,offsets=[v+1 for v in cmd["offsets"]]),resized(12)]
        calls=[]
        def record(*a,**kw):calls.append(a[1]);return dispatch(*a,**kw)
        base=SimtMotionBackend(add,dispatcher=dispatch).submit_batch(mixed)
        backend=SimtMotionBackend(add,dispatcher=record,reuse_prefix=True)
        self.assertEqual(backend.submit_batch(mixed),base)
        self.assertEqual(len(calls),3);self.assertEqual(backend.last_stats.reused_commands,4)
        self.assertEqual(backend.last_stats.output_bytes,sum(len(x) for x in base))
        self.assertEqual(calls[0],12*len(cmd["offsets"]))
        self.assertEqual(backend.last_stats.active_lanes,sum(calls))
        print("Distinct-length prefix reuse: 7 logical commands ->",len(calls),"dispatches, exact ordering")

    def test_prefix_invalid_late_command_and_corrupt_longest(self):
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8));calls=[]
        def corrupt(*a,**kw):
            calls.append(a[1]);r=dispatch(*a,**kw);r.buffer=b"\xff"*len(r.buffer);return r
        backend=SimtMotionBackend(add,dispatcher=corrupt,reuse_prefix=True)
        n=12*len(cmd["offsets"]);long=dict(cmd,frames=12,active_invocations=n,output_bytes=n*4,group_counts=[(n+7)//8,1,1])
        with self.assertRaises(ValueError):backend.submit_batch([cmd,dict(long,output_bytes=1)])
        self.assertEqual(calls,[])
        with self.assertRaisesRegex(ValueError,"backend buffer"):backend.submit_batch([cmd,long])
        self.assertEqual(calls,[n]);self.assertIsNone(backend.last_stats)

    def test_selected_program_motion_backend_prefix_and_exact_value(self):
        calls=[]
        def select(words,bank,*,output_register,mask):
            self.assertEqual(words,(32|1024,));self.assertEqual(output_register,2)
            return tuple(x+y if m else 0 for x,y,m in zip(bank[0],bank[1],mask))
        def grid(words,n,register_at,*,selected_executor,output_register,verifier,lanes,max_output_bytes,workers):
            calls.append(n)
            def executor(op,a,b,*,mask,prior):
                self.assertEqual(op,"add")
                bank=(a,b,prior,prior,prior,prior,prior,prior)
                return selected_executor(words,bank,output_register=output_register,mask=mask)
            return dispatch("add",n,lambda i:register_at(i)[:2],executor=executor,verifier=None,lanes=lanes,max_output_bytes=max_output_bytes,workers=workers)
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        backend=SimtMotionBackend(add,dispatcher=dispatch,selected_executor=select,program_dispatcher=grid,reuse_prefix=True)
        expected=SimtMotionBackend(add,dispatcher=dispatch).submit_batch([cmd,cmd])
        self.assertEqual(backend.submit_batch([cmd,cmd]),expected);self.assertEqual(len(calls),1)
        self.assertEqual(backend.last_stats.reused_commands,1)
        def corrupt(*a,**kw):
            r=grid(*a,**kw);r.buffer=bytes([255])*len(r.buffer);return r
        bad=SimtMotionBackend(add,dispatcher=dispatch,selected_executor=select,program_dispatcher=corrupt)
        with self.assertRaisesRegex(ValueError,"backend buffer"):bad(cmd)
        self.assertIsNone(bad.last_stats)
        with self.assertRaises(ValueError):SimtMotionBackend(add,dispatcher=dispatch,selected_executor=select)

    def test_direct_noncache_dispatch_integrity_and_metadata_budget(self):
        cmd=next(iter_motion_gpu_commands(self.compact,self.plan,lanes=8))
        calls=[]
        def bad(*a,**kw):
            calls.append(1);r=dispatch(*a,**kw);r.buffer=b"\xff"*len(r.buffer);return r
        backend=SimtMotionBackend(add,dispatcher=bad)
        with self.assertRaisesRegex(ValueError,"backend buffer"):backend(cmd)
        self.assertIsNone(backend.last_stats)
        oversized=dict(cmd,character_ids=["x"*257]*len(cmd["offsets"]))
        with self.assertRaises(ValueError):backend.submit_batch([cmd,oversized])
        self.assertEqual(calls,[1])

    def test_wide_cast_row_verification_and_reference_exact(self):
        from video_engine.story_gpu_motion import _MotionCommand, _reference
        for n in (1,7,8,32,128):
            for frames in (1,24):
                with self.subTest(cast=n,frames=frames):
                    offsets=tuple(99000+i for i in range(n));cast=tuple(f"c{i}" for i in range(n))
                    cmd=_MotionCommand("wide",frames,cast,offsets,(),(),32)
                    expected=struct.pack("<"+"I"*(n*frames),*(base+frame for frame in range(frames) for base in offsets))
                    self.assertEqual(_reference(cmd),expected)
                    self.assertEqual(SimtMotionBackend(add,dispatcher=dispatch)(cmd.wire()),expected)
                    for index in (0,len(expected)-1):
                        def corrupt(*a,**kw):
                            result=dispatch(*a,**kw);data=bytearray(result.buffer);data[index]^=1;result.buffer=bytes(data);return result
                        backend=SimtMotionBackend(add,dispatcher=corrupt,reuse_prefix=True)
                        with self.assertRaisesRegex(ValueError,"backend buffer"):
                            backend(cmd.wire())
                        self.assertIsNone(backend.last_stats)

class PrefixAllocationTests(unittest.TestCase):
    def test_short_prefix_is_same_immutable_object(self):
        from video_engine.story_gpu_motion import _MotionCommand
        def cmd(frames):
            return _MotionCommand("job",frames,("a","b"),(2,7),("asset","asset"),("a"*64,"b"*64),8).wire()
        backend=SimtMotionBackend(add,dispatcher=dispatch,reuse_prefix=True)
        rows=backend.submit_batch([cmd(3),cmd(12),cmd(3),cmd(6),cmd(3),cmd(6)])
        self.assertEqual(rows[0],rows[1][:24])
        self.assertEqual(rows[3],rows[1][:48])
        self.assertIs(rows[0],rows[2]);self.assertIs(rows[0],rows[4]);self.assertIs(rows[3],rows[5])
        self.assertEqual(backend.last_stats.reused_commands,5)

