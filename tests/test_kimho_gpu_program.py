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
