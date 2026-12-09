# -*- coding: utf-8 -*-
"""verify_ijl15_proxy.py — 自写 ijl15 代理字节级验证 (v2, no-CRT)
检查:
  1) 导出表: 恰好 6 个, 名字/序号与原版逐位一致 (1..6), i386, dllname=ijl15.dll
  2) 每个 thunk 首指令 = FF 25 <abs32> (jmp dword ptr [slot]), 槽位连续且在 .data
  3) 关键串: ASCII 窄串 + 宽字面量 (UTF-16LE)
  4) 导入表: 仅 kernel32 (no-CRT, 与原版一致)
  5) 基重定位表存在 (FF 25 绝对地址依赖它)
  6) 入口点有效 (指向 _dll_startup)
用法: python verify_ijl15_proxy.py [dll路径]
"""
import io, sys, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR> LX\DfoVibration_90CN\DLL源码\release\ijl15.dll"

EXPECT = [(1, "ijlGetLibVersion"), (2, "ijlInit"), (3, "ijlFree"),
          (4, "ijlRead"), (5, "ijlWrite"), (6, "ijlErrorStr")]

def wide(s):
    return s.encode("utf-16le")

ok = True
pe = pefile.PE(DLL)
ok &= pe.FILE_HEADER.Machine == 0x14C
print("PASS" if pe.FILE_HEADER.Machine == 0x14C else "FAIL", "machine i386")

# 1) 导出表
exp = pe.DIRECTORY_ENTRY_EXPORT
name = pe.get_string_at_rva(exp.struct.Name).decode()
got = sorted((s.ordinal, s.name.decode()) for s in exp.symbols)
print(("PASS" if name == "ijl15.dll" else "FAIL"), "export dllname =", name)
ok &= name == "ijl15.dll"
print(("PASS" if got == sorted(EXPECT) else "FAIL"), "exports =", got)
ok &= got == sorted(EXPECT)

# 2) thunk 指令
md = Cs(CS_ARCH_X86, CS_MODE_32)
slots = []
for ordinal, fname in EXPECT:
    rva = next(s.address for s in exp.symbols if s.ordinal == ordinal)
    code = pe.get_data(rva, 8)[0:6]
    ins = next(md.disasm(bytes(code), 0))
    is_jmp = (ins.mnemonic == "jmp" and ins.bytes[0] == 0xFF and ins.bytes[1] == 0x25
              and len(ins.bytes) == 6)
    target_va = int.from_bytes(ins.bytes[2:6], "little") if is_jmp else 0
    print(("PASS" if is_jmp else "FAIL"),
          "%s @ord%d: %s %s -> 0x%08X" % (fname, ordinal, ins.mnemonic, ins.op_str, target_va))
    ok &= is_jmp
    if is_jmp:
        slots.append(target_va - pe.OPTIONAL_HEADER.ImageBase)   # 转 RVA
consecutive = all(slots[i + 1] - slots[i] == 4 for i in range(len(slots) - 1))
print(("PASS" if consecutive else "FAIL"), "thunk 槽位连续 (+4)")
ok &= consecutive
sec = next((s for s in pe.sections
            if s.VirtualAddress <= slots[0] < s.VirtualAddress + max(s.Misc_VirtualSize, 1)), None)
secname = sec.Name.split(b"\0")[0].decode() if sec else "??"
print(("PASS" if secname == ".data" else "FAIL"), "slot 所在节:", secname)
ok &= secname == ".data"

# 3) 关键串 (窄 + 宽)
data = open(DLL, "rb").read()
for label, pat in [
    ("窄 build 标记", b"vib-pluginhost-1"),
    ("窄 ini 名", b"ijl15_plugins.ini"),
    ("宽 ijl15_real.dll", wide("ijl15_real.dll")),
    ("宽 90CN.dll", wide("90CN.dll")),
    ("宽 ijl15_plugins.ini", wide("ijl15_plugins.ini")),
    ("窄 plugin 日志串", b"plugin[%d] loaded base=%p"),
    ("窄 warn 串", b"warn: 90CN.dll not listed"),
    ("窄 回退串", b"no plugin ini, fallback to default hook"),
    ("窄 attach done", b"proxy attach done"),
]:
    n = data.count(pat)
    print(("PASS" if n >= 1 else "FAIL"), label, "x%d" % n)
    ok &= n >= 1

# 4) 导入表: 仅 kernel32
imports = sorted(e.dll.decode().lower() for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []))
print(("PASS" if imports == ["kernel32.dll"] else "FAIL"), "imports =", imports)
ok &= imports == ["kernel32.dll"]

# 5) 基重定位
has_reloc = hasattr(pe, "DIRECTORY_ENTRY_BASERELOC")
print(("PASS" if has_reloc else "FAIL"), "基重定位表存在 (FF 25 依赖)")
ok &= has_reloc

# 6) 入口点
ep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
print(("PASS" if ep else "FAIL"), "入口点 RVA = 0x%X" % ep)
ok &= bool(ep)

print("size:", len(data))
print("md5", hashlib.md5(data).hexdigest())
print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
