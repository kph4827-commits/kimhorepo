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

    def test_program_grid_fused_three_ops_and_tail(self):
        from video_engine.kimho_gpu_scheduler import dispatch_u32_program_grid
        def ins(op,d,a,b):return op|(d<<4)|(a<<7)|(b<<10)
        words=[ins(0,3,0,1),ins(2,4,3,2),ins(1,5,4,1)]
        calls=[];seen=[]
        def row(i):seen.append(i);return (i,7,3,0,0,0,99,123)
        def program(code,bank,*,mask):
            calls.append(1);bank=[list(v) for v in bank]
            for w in code:
                op=w&15;d=(w>>4)&7;a=(w>>7)&7;b=(w>>10)&7
                for i,m in enumerate(mask):
                    if m:
                        x,y=bank[a][i],bank[b][i]
                        bank[d][i]=((x+y) if op==0 else (x-y) if op==1 else (x*y))&0xffffffff
            return bank
        r=dispatch_u32_program_grid(words,1025,row,executor=program,lanes=32,workers=3,output_register=5)
        self.assertEqual(seen,list(range(1025)));self.assertEqual(len(calls),33)
        self.assertEqual(struct.unpack("<1025I",r.buffer),tuple((i+7)*3-7 for i in range(1025)))
        self.assertEqual((r.plan.groups,r.plan.padded_lanes,r.max_inflight),(33,31,3))
        separate=[]
        def alu(op,a,b,*,mask,prior):
            separate.append(op)
            return tuple(((x+y) if op=="add" else (x-y) if op=="sub" else (x*y))&0xffffffff if m else p
                         for x,y,m,p in zip(a,b,mask,prior))
        add=dispatch_u32_grid("add",1025,lambda i:(i,7),executor=alu,lanes=32)
        mult=dispatch_u32_grid("mul",1025,lambda i:(struct.unpack_from("<I",add.buffer,i*4)[0],3),executor=alu,lanes=32)
        sub=dispatch_u32_grid("sub",1025,lambda i:(struct.unpack_from("<I",mult.buffer,i*4)[0],7),executor=alu,lanes=32)
        self.assertEqual(sub.buffer,r.buffer);self.assertEqual(len(separate),99)
        print("Fused three-operation grid:",len(separate),"separate group dispatches ->",len(calls),"program dispatches, exact output")

    def test_program_preflight_verification_and_padding_every_register(self):
        from video_engine.kimho_gpu_scheduler import dispatch_u32_program_grid
        seen=[]
        def row(i):seen.append(i);return (1,)*8
        def good(words,bank,*,mask):return bank
        with self.assertRaisesRegex(ValueError,"program grid"):dispatch_u32_program_grid([0,8192],3,row,executor=good)
        self.assertEqual(seen,[])
        def corrupt(words,bank,*,mask):
            q=[list(r) for r in bank];q[7][-1]=3;return q
        with self.assertRaisesRegex(ValueError,"padded"):
            dispatch_u32_program_grid([0],3,row,executor=corrupt,lanes=4)
        def wrong(words,bank,*,mask):
            q=[list(r) for r in bank];q[7][0]=3;return q
        with self.assertRaisesRegex(ValueError,"verification"):
            dispatch_u32_program_grid([0],4,row,executor=wrong,verifier=good,lanes=4)
        with self.assertRaisesRegex(ValueError,"registers"):
            dispatch_u32_program_grid([0],4,lambda i:(0,)*7,executor=good,lanes=4)

    def test_selected_executor_padded_tail_verifier_and_legacy_equivalence(self):
        from video_engine.kimho_gpu_scheduler import dispatch_u32_program_grid
        words=(32|1024,) # add r2 = r0+r1
        def row(i):return (i,5,0,0,0,0,0,0)
        def full(w,bank,*,mask):
            a=list(bank);a[2]=tuple(x+y if m else old for x,y,m,old in zip(a[0],a[1],mask,a[2]));return a
        selected_words=[]
        def selected(w,bank,*,output_register,mask):
            result=full(w,bank,mask=mask)[output_register];selected_words.append(len(result));return result
        old=dispatch_u32_program_grid(words,1025,row,executor=full,output_register=2,lanes=32)
        new=dispatch_u32_program_grid(words,1025,row,selected_executor=selected,verifier=full,output_register=2,lanes=32,workers=3)
        self.assertEqual(new.buffer,old.buffer)
        self.assertEqual(sum(selected_words),33*32)
        self.assertEqual(struct.unpack("<1025I",new.buffer),tuple(i+5 for i in range(1025)))
        with self.assertRaises(ValueError):dispatch_u32_program_grid(words,4,row,executor=full,selected_executor=selected)
        def bad(w,bank,*,output_register,mask):return (5,)*len(mask)
        with self.assertRaisesRegex(ValueError,"padded"):dispatch_u32_program_grid(words,3,row,selected_executor=bad,lanes=4)
        with self.assertRaisesRegex(ValueError,"verification"):dispatch_u32_program_grid(words,4,row,selected_executor=bad,verifier=full,output_register=2,lanes=4)
        print("Selected grid backend result: 8448 ->",sum(selected_words),"padded words for 33x32 groups; exact selected output")

    def test_unknown_opcode_and_unbounded_verifier_preflight(self):
        visits=[]
        def operands(i):visits.append(i);return i,1
        for opcode in ("invalid","",None):
            with self.assertRaises(ValueError):dispatch_u32_grid(opcode,4,operands,executor=fake_add)
        self.assertEqual(visits,[])
        def unsafe_iter():
            raise AssertionError("Untrusted verifier iterable must not be consumed")
            yield 0
        with self.assertRaisesRegex(ValueError,"verification"):
            dispatch_u32_grid("add",4,operands,executor=fake_add,verifier=lambda *a,**kw:unsafe_iter(),lanes=4)
        with self.assertRaisesRegex(ValueError,"verification"):
            dispatch_u32_grid("add",4,operands,executor=fake_add,verifier=lambda *a,**kw:(True,2,3,4),lanes=4)

class WorkgroupBudgetTests(unittest.TestCase):
    def test_budget_rejects_before_any_callback(self):
        from video_engine.kimho_gpu_scheduler import dispatch_u32_program_grid
        calls=[]
        def row(i):calls.append(i);return (i,1)
        with self.assertRaisesRegex(ValueError,"workgroup budget"):
            dispatch_u32_grid("add",9,row,executor=fake_add,lanes=4,max_groups=2)
        with self.assertRaisesRegex(ValueError,"workgroup budget"):
            dispatch_u32_program_grid([0],9,row,executor=lambda *a:None,lanes=4,max_groups=2)
        self.assertEqual(calls,[])
        for bad in (0,True,1048577):
            with self.assertRaises(ValueError):plan_grid(1,max_groups=bad)
        self.assertEqual(plan_grid(8,4,max_groups=2).groups,2)

    def test_single_group_avoids_worker_pool(self):
        from unittest.mock import patch
        with patch("video_engine.kimho_gpu_scheduler.ThreadPoolExecutor",
                   side_effect=AssertionError("unneeded pool")):
            result=dispatch_u32_grid("add",3,lambda i:(i,1),executor=fake_add,lanes=4,workers=8)
        self.assertEqual(struct.unpack("<3I",result.buffer),(1,2,3))
        self.assertEqual(result.max_inflight,1)

