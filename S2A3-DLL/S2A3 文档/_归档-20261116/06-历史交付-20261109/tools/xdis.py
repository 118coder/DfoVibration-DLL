"""Disassemble nengine.dll regions with capstone and look for XOR/decrypt loops."""
import os, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
PATH = os.path.join(ROOT,"nengine.dll")
data = open(PATH,"rb").read()

# .text: va 0x1000 size 0x642da raw 0x1000 ; image base 0x10000000
TEXT_VA = 0x1000; TEXT_SIZE = 0x642DA; TEXT_RAW = 0x1000; BASE = 0x10000000
text = data[TEXT_RAW:TEXT_RAW+TEXT_SIZE]

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

def disasm(start_va, count=200):
    off = start_va - BASE - TEXT_VA   # index into text
    code = text[off:off+0x600]
    out=[]
    for ins in md.disasm(code, start_va):
        out.append(ins)
        if len(out)>=count: break
    return out

def show(start_va, count=120):
    print("="*100)
    print("disasm @", hex(start_va))
    for ins in disasm(start_va, count):
        print(f"{ins.address:08x}  {ins.bytes.hex():<16} {ins.mnemonic:<8}{ins.op_str}")

if __name__ == "__main__":
    show(int(sys.argv[1],16) if len(sys.argv)>1 else 0x10037580,
         int(sys.argv[2]) if len(sys.argv)>2 else 140)
