import struct
import threading
import unittest
from video_engine.kimho_gpu_scheduler import plan_grid,dispatch_u32_grid,contiguous_u32_transactions

def fake_add(op,a,b,*,mask,prior):
    if op!="add":raise ValueError("unsupported")
    return tuple((x+y)&0xffffffff if active else p for x,y,active,p in zip(a,b,mask,prior))

class SchedulerTests(unittest.TestCase):
    def test_masked_tail_order_and_no_padding_operand_reads(self):
        visited=[]
        def operand(i):visited.append(i);return i,i*2
        r=dispatch_u32_grid("add",1025,operand,executor=fake_add,verifier=fake_add,lanes=32)
        self.assertEqual(visited,list(range(1025)))
        self.assertEqual(struct.unpack("<1025I",r.buffer),tuple(3*i for i in range(1025)))
        self.assertEqual((r.plan.groups,r.plan.padded_lanes,r.max_inflight),(33,31,1))
        self.assertEqual(len(r.buffer),4100)

    def test_parallel_groups_actually_overlap_and_preserve_order(self):
        barrier=threading.Barrier(2,timeout=5);threads=set();lock=threading.Lock()
        def execute(*args,**kw):
            with lock:threads.add(threading.get_ident())
            barrier.wait()
            return fake_add(*args,**kw)
        r=dispatch_u32_grid("add",64,lambda i:(i,7),executor=execute,verifier=fake_add,lanes=32,workers=2)
        self.assertEqual(len(threads),2)
        self.assertEqual(struct.unpack("<64I",r.buffer),tuple(i+7 for i in range(64)))
        self.assertEqual(r.max_inflight,2)

    def test_verification_and_padding_failure(self):
        def padded(op,a,b,**kw):
            v=list(fake_add(op,a,b,**kw));v[-1]=9;return v
        with self.assertRaisesRegex(ValueError,"padded"):
            dispatch_u32_grid("add",5,lambda i:(i,1),executor=padded,lanes=4)
        def wrong(op,a,b,**kw):
            v=list(fake_add(op,a,b,**kw));v[0]^=1;return v
        with self.assertRaisesRegex(ValueError,"verification"):
            dispatch_u32_grid("add",8,lambda i:(i,1),executor=wrong,verifier=fake_add,lanes=4,workers=2)
        with self.assertRaises(ValueError):plan_grid(100,max_output_bytes=399)

    def test_contiguous_cache_line_model(self):
        self.assertEqual(contiguous_u32_transactions(32),2)
        self.assertEqual(contiguous_u32_transactions(32,base_byte=4),3)
        self.assertEqual(contiguous_u32_transactions(1025),65)
        for kw in ({"base_byte":1},{"line_bytes":3}):
            with self.assertRaises(ValueError):contiguous_u32_transactions(1,**kw)

    def test_packed_group_and_tail_all_lane_widths(self):
        for lanes in (4,8,16,32,64,128,256):
            for count in (lanes-1,lanes,lanes+1,2*lanes+3):
                for workers in (1,3):
                    with self.subTest(lanes=lanes,count=count,workers=workers):
                        r=dispatch_u32_grid('add',count,lambda i:(0xffffffff,i+1),executor=fake_add,
                                            lanes=lanes,workers=workers,verifier=fake_add)
                        self.assertEqual(r.buffer,struct.pack(f'<{count}I',*range(count)))
        print('Packed output parity: 56 grid configurations; 16385 word writes -> 129 group packs at 128 lanes')
