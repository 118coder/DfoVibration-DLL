"""Find and disassemble code referencing a given VA in nengine.dll."""
import os, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
PATH = os.path.join(ROOT,"nengine.dll")
data = open(PATH,"rb").read()
BASE = 0x10000000
TEXT_VA, TEXT_SIZE, TEXT_RAW = 0x1000, 0x642DA, 0x1000
text = data[TEXT_RAW:TEXT_RAW+TEXT_SIZE]
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail=True

def find_refs(va):
    pat = struct.pack("<I", va)
    out=[]; pos=0
    while True:
        i = data.find(pat, pos)
        if i<0: break
        if TEXT_RAW <= i < TEXT_RAW+TEXT_SIZE: out.append(i)
        pos=i+1
    return out

def dis(start_va, n=60, ctx=0):
    off = start_va - BASE - TEXT_VA
    code = text[max(0,off-ctx):off-ctx+0x400]
    res=[]
    for ins in md.disasm(code, start_va-ctx):
        res.append(ins)
        if len(res)>=n: break
    return res

def show(start_va, n=80, ctx=0):
    for ins in dis(start_va, n, ctx):
        print(f"{ins.address:08x}  {ins.bytes.hex():<18} {ins.mnemonic:<8}{ins.op_str}")

if __name__=="__main__":
    targets = sys.argv[1:] or ["0x1006809c"]
    for t in targets:
        va=int(t,16)
        refs=find_refs(va)
        print("="*100)
        print(f"VA {va:#x}: {len(refs)} refs -> {[hex(BASE+r) for r in refs[:10]]}")
        for r in refs[:3]:
            print(f"--- around {BASE+r:#x} ---")
            show(BASE+r, 45, ctx=0x60)
