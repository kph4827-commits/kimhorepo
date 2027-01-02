import unittest
from video_engine.kimho_gpu_core import encode_instruction,decode_instruction,execute_program_u32,execute_u32

class ProgramTests(unittest.TestCase):
    def test_encoding_register_dependencies_and_mask(self):
        program=[encode_instruction("add",2,0,1),encode_instruction("mul",2,2,1),encode_instruction("xor",3,2,0)]
        self.assertEqual(decode_instruction(program[0]),("add",2,0,1))
        regs=[(2,10),(3,20),(99,98),(77,76)]+[(0,0)]*4
        result=execute_program_u32(program,regs,mask=(1,0))
        self.assertEqual(result[2],(15,98));self.assertEqual(result[3],(13,76))
        self.assertEqual(regs[2],(99,98))
    def test_invalid_late_instruction_no_execution(self):
        calls=[]
        def backend(*args,**kwargs):
            calls.append(1);return execute_u32(*args,**kwargs)
        with self.assertRaisesRegex(ValueError,"instruction"):
            execute_program_u32([encode_instruction("add",0,0,1),1<<15],[(1,)]*8,executor=backend)
        self.assertEqual(calls,[])
    def test_backend_mismatch_and_full_bank_validation(self):
        with self.assertRaisesRegex(ValueError,"backend mismatch"):
            execute_program_u32([encode_instruction("add",0,0,1)],[(1,)]*8,executor=lambda *a,**kw:(8,))
        with self.assertRaises(ValueError):execute_program_u32([0],[(1,)]*7+[(True,)])

class NativeProgramTests(unittest.TestCase):
    def test_whole_program_native_parity_and_atomic_validation(self):
        import ctypes,random,shutil,subprocess,tempfile
        from pathlib import Path
        from video_engine.kimho_gpu_core import OPS,NativeU32Core
        if not shutil.which('cc'):self.skipTest('C compiler required')
        src=Path(__file__).resolve().parents[1]/'video_engine/native/kimho_u32_core.c'
        with tempfile.TemporaryDirectory() as d:
            lib=Path(d)/'core.so'
            subprocess.run(['cc','-std=c99','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(src),'-o',str(lib)],check=True)
            core=NativeU32Core(lib);rng=random.Random(155)
            for n in (1,7,32,129,256):
                regs=[[rng.getrandbits(32) for _ in range(n)] for _ in range(8)]
                mask=[rng.randrange(2) for _ in range(n)]
                words=[encode_instruction(OPS[i%12],*([rng.randrange(8) for _ in range(3)])) for i in range(64)]
                expected=execute_program_u32(words,regs,mask=mask)
                self.assertEqual(core.execute_program(words,regs,mask=mask),expected)
                self.assertEqual(core.execute_program(words,regs,mask=mask,verify=False),expected)
                self.assertEqual(execute_program_u32(words,regs,mask=mask,executor=core),expected)
            bank=(ctypes.c_uint32*8)(*range(8)); original=tuple(bank)
            fn=core._library.kimho_u32_program_v1
            words=(ctypes.c_uint16*2)(encode_instruction('add',0,0,1),0x8000)
            self.assertEqual(fn(1,2,words,(ctypes.c_uint8*1)(1),bank),1)
            self.assertEqual(tuple(bank),original)
            self.assertEqual(fn(1,1,words,(ctypes.c_uint8*1)(2),bank),1)
            self.assertEqual(tuple(bank),original)
            self.assertRaises(ValueError,core.execute_program,[0x8000],[(1,)]*8)
            print('Native register program: 64 instructions per program, 5 lane widths, one native ABI call instead of 64')

    def test_native_lane_local_live_registers_and_mask(self):
        import random,subprocess,tempfile,shutil
        from pathlib import Path
        from video_engine.kimho_gpu_core import NativeU32Core,OPS
        if not shutil.which("cc"):self.skipTest("C compiler required")
        src=Path(__file__).resolve().parents[1]/"video_engine/native/kimho_u32_core.c"
        with tempfile.TemporaryDirectory() as d:
            library=Path(d)/"core.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(src),"-o",str(library)],check=True)
            core=NativeU32Core(library);rng=random.Random(156);cases=0
            for n in (1,4,31,128,256):
                for count in (1,2,3,17,64):
                    for pattern in (0,1,2):
                        registers=[[rng.getrandbits(32) for _ in range(n)] for r in range(8)]
                        mask=[0]*n if pattern==0 else [1]*n if pattern==1 else [i%9==0 for i in range(n)]
                        mask=list(map(int,mask))
                        if count==1:words=[encode_instruction("add",7,0,1)]
                        elif count==2:words=[encode_instruction("mul",7,0,1),encode_instruction("xor",7,7,7)]
                        else:words=[encode_instruction(rng.choice(OPS),rng.randrange(8),rng.randrange(8),rng.randrange(8)) for _ in range(count)]
                        expected=execute_program_u32(words,registers,mask=mask)
                        self.assertEqual(core.execute_program(words,registers,mask=mask,verify=False),expected);cases+=1
                        for i,on in enumerate(mask):
                            if not on:self.assertTrue(all(expected[r][i]==registers[r][i] for r in range(8)))
            print("Lane-local register bank parity:",cases,"program/mask shapes; read-before-write and inactive lanes verified")

    def test_selected_native_dead_code_and_inactive_lane_parity(self):
        import ctypes,random,shutil,subprocess,tempfile
        from pathlib import Path
        from video_engine.kimho_gpu_core import NativeU32Core,OPS
        if not shutil.which("cc"):self.skipTest("C compiler required")
        src=Path(__file__).resolve().parents[1]/"video_engine/native/kimho_u32_core.c"
        with tempfile.TemporaryDirectory() as d:
            lib=Path(d)/"core.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(src),"-o",str(lib)],check=True)
            core=NativeU32Core(lib);rng=random.Random(157);cases=0
            for n in (1,7,32,256):
                regs=[[rng.getrandbits(32) for _ in range(n)] for r in range(8)]
                for count in (1,9,64):
                    words=[encode_instruction(rng.choice(OPS),rng.randrange(8),rng.randrange(8),rng.randrange(8)) for _ in range(count)]
                    for mask in ([0]*n,[1]*n,[int(i%5==0) for i in range(n)]):
                        ref=execute_program_u32(words,regs,mask=mask)
                        for selected in range(8):
                            self.assertEqual(core.execute_program_selected(words,regs,mask=mask,output_register=selected,verify=False),ref[selected]);cases+=1
            # Overwrite kills the first assignment; no instruction writes r7.
            words=[encode_instruction("mul",2,0,1),encode_instruction("add",2,4,5),encode_instruction("xor",2,2,6)]
            regs=[(x,) for x in range(8)]
            self.assertEqual(core.execute_program_selected(words,regs,output_register=7),(7,))
            self.assertEqual(core.execute_program_selected(words,regs,output_register=2),((4+5)^6,))
            fn=core._library.kimho_u32_program_selected_v1
            bank=(ctypes.c_uint32*8)(*range(8));out=(ctypes.c_uint32*1)(999)
            bad=(ctypes.c_uint16*2)(words[0],0x8000);mask=(ctypes.c_uint8*1)(1)
            self.assertEqual(fn(1,2,bad,mask,bank,7,out),1)
            self.assertEqual((tuple(bank),tuple(out)),(tuple(range(8)),(999,)))
            self.assertRaises(ValueError,core.execute_program_selected,[0x8000],regs,output_register=7)
            print("Selected register parity:",cases,"program/mask/register cases; output words 8N -> N")

    def test_checked_native_buffer_lengths_no_write(self):
        import ctypes,shutil,subprocess,tempfile
        from pathlib import Path
        from video_engine.kimho_gpu_core import NativeU32Core
        if not shutil.which("cc"):self.skipTest("C compiler required")
        with tempfile.TemporaryDirectory() as d:
            lib=Path(d)/"core.so"
            src=Path(__file__).resolve().parents[1]/"video_engine/native/kimho_u32_core.c"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(src),"-o",str(lib)],check=True)
            core=NativeU32Core(lib)
            words=(ctypes.c_uint16*1)(encode_instruction("add",2,0,1))
            mask=(ctypes.c_uint8*2)(1,1)
            bank=(ctypes.c_uint32*16)(*range(16));out=(ctypes.c_uint32*2)(99,99)
            fn=core._library.kimho_u32_program_selected_checked_v2
            fn.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint16),ctypes.c_size_t,
                ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t,ctypes.POINTER(ctypes.c_uint32),ctypes.c_size_t,
                ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32),ctypes.c_size_t]
            fn.restype=ctypes.c_int
            for wc,mc,bc,oc in ((0,2,16,2),(1,1,16,2),(1,2,15,2),(1,2,16,1),(2,2,16,2)):
                with self.subTest(counts=(wc,mc,bc,oc)):
                    self.assertEqual(fn(2,1,words,wc,mask,mc,bank,bc,2,out,oc),1)
                    self.assertEqual(tuple(out),(99,99))
            self.assertEqual(fn(2,1,words,1,mask,2,bank,16,2,out,2),0)
            self.assertEqual(tuple(out),(2,4))
            self.assertEqual(tuple(bank),tuple(range(16)))
            self.assertEqual(core.execute_program_selected([words[0]],[(2*i,2*i+1) for i in range(8)],output_register=2),(2,4))

class SelectedCPUReferenceTests(unittest.TestCase):
    def test_selected_matches_all_registers_random_programs(self):
        import random
        from video_engine.kimho_gpu_core import OPS,execute_program_selected_u32
        rng=random.Random(159)
        for _ in range(24):
            reg=[tuple(rng.getrandbits(32) for _ in range(9)) for _ in range(8)]
            mask=[rng.randrange(2) for _ in range(9)]
            words=[encode_instruction(rng.choice(OPS),*(rng.randrange(8) for _ in range(3))) for _ in range(24)]
            expected=execute_program_u32(words,reg,mask=mask)
            for i in range(8):
                self.assertEqual(execute_program_selected_u32(words,reg,mask=mask,output_register=i),expected[i])

    def test_dead_code_is_never_executed_but_is_validated(self):
        from unittest.mock import patch
        from video_engine import kimho_gpu_core as c
        words=[c.encode_instruction("mul",7,3,4)]*63+[c.encode_instruction("add",2,0,1)]
        reg=[(i,i+1) for i in range(8)]
        with patch.object(c,"execute_u32",wraps=c.execute_u32) as op:
            self.assertEqual(c.execute_program_selected_u32(words,reg,output_register=2,mask=[1,0]),(1,3))
            self.assertEqual(op.call_count,1)
            with self.assertRaises(ValueError):
                c.execute_program_selected_u32(words+[8192],reg,output_register=2)
            with self.assertRaises(ValueError):
                c.execute_program_selected_u32([8192,words[-1]],reg,output_register=2)
            self.assertEqual(op.call_count,1)

