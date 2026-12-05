#!/usr/bin/env python
"""dnf_pvf_capture - pull decrypted Script.pvf content out of a live DNF.exe.

Read-only and injection-free: it never loads a library into the game, never
patches anything and never writes to the target.  It simply opens the process
with PROCESS_VM_READ, walks its committed memory and looks for DNF script
plaintext ("#PVF_File", "[name]", GBK text ...).  When the client decodes the
PVF, the scripts end up in its heap and we copy the containing allocation out.

Why this instead of a Frida dump: the client's .text is VMProtect-virtualised
(measured: 0.00% change in memory vs disk), so there is no plaintext code image
to dump -- but the *decoded data* has to exist somewhere, and it is plaintext.

Must run elevated (the game runs elevated; reading it needs the same rights).

Usage
    python dnf_pvf_capture.py                 # wait for a running DNF.exe
    python dnf_pvf_capture.py --launch        # start start\\DNFchina.exe first
    python dnf_pvf_capture.py --pid 1234
"""
from __future__ import annotations

import argparse, ctypes, ctypes.wintypes as wt, os, sys, time, json, re
from datetime import datetime

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
LAUNCHER = os.path.join(ROOT, "start", "DNFchina.exe")

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

MEM_COMMIT = 0x1000
MEM_PRIVATE, MEM_MAPPED, MEM_IMAGE = 0x20000, 0x40000, 0x1000000
PAGE_GUARD = 0x100
PAGE_NOACCESS = 0x01
PAGE_READONLY, PAGE_READWRITE, PAGE_WRITECOPY = 0x02, 0x04, 0x08
PAGE_EXECUTE_READ, PAGE_EXECUTE_READWRITE, PAGE_EXECUTE_WRITECOPY = 0x20, 0x40, 0x80

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [wt.HANDLE, wt.LPCVOID, ctypes.c_void_p, ctypes.c_size_t]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [wt.HANDLE, wt.LPCVOID, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.IsWow64Process.argtypes = [wt.HANDLE, ctypes.POINTER(wt.BOOL)]

# DNF script markers.  "#PVF_File" is the first line of every script in the PVF.
NEEDLES = [
    (b"#PVF_File", 0),
    (b"#PVF_", 0),
    (b"[stringtable]", 0),
    (b"[cooltime]", 0),
    (b"[equipment]", 0),
    (b"[name]", 0),
    (b"[skill]", 0),
    (b"Script/", 0),
]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


PROC_NAMES = ("dnf.exe", "dnf_unpacked.exe", "dnf_local.exe", "dnf70_v50.exe")

# launchers, most specific first; the DNF一键包 client needs its server up first
LAUNCHER_CANDIDATES = [
    r"<USERPROFILE>\Desktop\DNF一键包\2_start_client.bat",
]


def find_pid(names=PROC_NAMES):
    """Return (pid, matched_name) of the first process whose image name matches."""
    if isinstance(names, str):
        names = (names,)
    want = {n.lower() for n in names}
    TH32CS_SNAPPROCESS = 0x2
    class PROCESSENTRY32(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD),
                    ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                    ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                    ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_char * 260)]
    k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
    k32.Process32First.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
    k32.Process32Next.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap in (0, -1, 0xFFFFFFFF) or not snap:
        return None
    try:
        e = PROCESSENTRY32(); e.dwSize = ctypes.sizeof(PROCESSENTRY32)
        ok = k32.Process32First(snap, ctypes.byref(e))
        while ok:
            nm = e.szExeFile.decode("latin1").lower()
            if nm in want:
                return (e.th32ProcessID, nm)
            ok = k32.Process32Next(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return None


def snapshot_regions(h):
    """Yield (base, size, protect, type) for committed readable regions."""
    addr = 0
    ONE = 1 << 47
    mbi = ctypes.create_string_buffer(64)
    while addr < ONE:
        got = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), mbi, ctypes.sizeof(mbi))
        if not got:
            break
        base = ctypes.c_void_p.from_buffer(mbi, 0).value or 0
        rsize = ctypes.c_size_t.from_buffer(mbi, 24).value
        state = ctypes.c_uint32.from_buffer(mbi, 32).value
        prot = ctypes.c_uint32.from_buffer(mbi, 36).value
        typ = ctypes.c_uint32.from_buffer(mbi, 40).value
        if rsize == 0:
            break
        if state == MEM_COMMIT and not (prot & PAGE_GUARD) and not (prot & PAGE_NOACCESS):
            if prot & (PAGE_READONLY | PAGE_READWRITE | PAGE_WRITECOPY |
                       PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY):
                yield int(base), int(rsize), int(prot), int(typ)
        addr = base + rsize


def read_mem(h, addr, size, buf):
    n = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(n)):
        return 0
    return n.value


def gbk_density_blocks(data: bytes, block: int = 1 << 16):
    """Return [(offset, density)] for 64 KB blocks that look like GBK text."""
    try:
        import numpy as np
    except ImportError:
        return []
    a = np.frombuffer(data, dtype=np.uint8)
    n = (len(a) - 1) // block * block // 1
    if len(a) < block * 2:
        return []
    nb = len(a) // block
    out = []
    for i in range(nb):
        seg = a[i * block:(i + 1) * block]
        hi = (seg[:-1] >= 0xB0) & (seg[:-1] <= 0xF7)
        lo = (seg[1:] >= 0xA1) & (seg[1:] <= 0xFE)
        d = float((hi & lo).mean())
        if d > 0.12:
            out.append((i * block, d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--launch", dest="launch", action="store_true", default=None,
                    help="启动 start\\DNFchina.exe（默认：没在运行就自动启动）")
    ap.add_argument("--no-launch", dest="launch", action="store_false",
                    help="只等待，不启动游戏")
    ap.add_argument("--wait", type=float, default=180.0, help="等待 DNF.exe 出现的秒数")
    ap.add_argument("--pid", type=int)
    ap.add_argument("--out")
    ap.add_argument("--duration", type=float, default=900.0)
    ap.add_argument("--interval", type=float, default=3.0)
    ap.add_argument("--max-dump-mb", type=int, default=128)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--selftest", action="store_true",
                    help="scan this python process instead (validates the scanner)")
    ap.add_argument("--pause", action="store_true",
                    help="wait for Enter at the end (keeps an elevated window open)")
    args = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if not is_admin():
        print("!! 当前不是管理员，读提权运行的 DNF.exe 会失败 (access denied)")
        print("   请右键 -> 以管理员身份运行，或直接用 一键抓取PVF.cmd")
        print()

    outdir = args.out or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "out", "pvf_capture_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(outdir, exist_ok=True)
    print("输出目录:", outdir)

    pid = os.getpid() if args.selftest else args.pid
    if not pid:
        r = find_pid()
        if r:
            pid = r[0]
            print(f"发现正在运行的 DNF.exe (pid {pid})")
        elif args.launch is False:
            print("DNF.exe 没在运行，且指定了 --no-launch，退出。")
            return 4
        else:
            launcher = os.environ.get("DNF_LAUNCHER")
            if not launcher:
                for c in LAUNCHER_CANDIDATES:
                    if os.path.exists(c):
                        launcher = c
                        break
            if not launcher:
                launcher = os.path.join(args.root, "start", "DNFchina.exe")
            if not os.path.exists(launcher):
                print("找不到启动器:", launcher)
                return 5
            import subprocess
            print("游戏没在运行 -> 正在启动:")
            print("   ", launcher)
            if launcher.lower().endswith(".bat"):
                print("   注意：如果它提示 7005 端口没起来，请先运行 1_start_server.bat")
            print("   请登录并走到【选角界面】。")
            try:
                if launcher.lower().endswith(".bat"):
                    subprocess.Popen(["cmd.exe", "/c", launcher],
                                     cwd=os.path.dirname(launcher))
                else:
                    subprocess.Popen([launcher], cwd=os.path.dirname(launcher))
            except OSError as e:
                print("启动失败:", e)
                print("如果提示需要提权，请用管理员身份运行本工具。")
                return 5

    if not pid:
        print(f"等待 DNF.exe 出现（最多 {args.wait:.0f} 秒）...")
        deadline = time.time() + args.wait
        while pid is None and time.time() < deadline:
            r = find_pid()
            if r:
                pid = r[0]
            else:
                time.sleep(0.5)
        if not pid:
            print("\n超时：没有等到 DNF.exe。")
            print("可能原因：启动器还需要登录 QQ 账号；或反外挂初始化失败。")
            print("请手动确认游戏能打开到登录界面后，再运行本工具（不加 --launch）。")
            if args.pause:
                try: input("\n按回车关闭 ...")
                except EOFError: pass
            return 6

    print("目标 pid:", pid)

    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION |
                        PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        print("OpenProcess 失败:", ctypes.get_last_error(),
              "(游戏是否也是以管理员身份运行的？)")
        return 3
    print("已打开进程")

    cap = args.max_dump_mb << 20
    CHUNK = 4 << 20
    buf = ctypes.create_string_buffer(CHUNK)
    seen_regions = set()
    hits = []
    t0 = time.time()
    pass_no = 0
    try:
        while time.time() - t0 < args.duration:
            pass_no += 1
            regions = list(snapshot_regions(h))
            private = [r for r in regions if r[3] in (MEM_PRIVATE, MEM_MAPPED)]
            total = sum(r[1] for r in private)
            print(f"[第 {pass_no} 轮] {len(private)} 个堆, {total/1e6:.0f} MB  (已用 {time.time()-t0:.0f}s)")

            for base, size, prot, typ in private:
                p = 0
                while p < size:
                    n = min(CHUNK, size - p)
                    got = read_mem(h, base + p, n, buf)
                    if not got:
                        break
                    data = buf.raw[:got]
                    found_here = False
                    for needle, _ in NEEDLES:
                        i = data.find(needle)
                        if i >= 0:
                            found_here = True
                            break
                    if not found_here:
                        for off, dens in gbk_density_blocks(data):
                            if dens > 0.20:
                                found_here = True
                                break
                    if found_here:
                        key = (base, size)
                        if key not in seen_regions:
                            seen_regions.add(key)
                            fname = f"region_{base:012x}_{size:08x}.bin"
                            path = os.path.join(outdir, fname)
                            written = 0
                            with open(path, "wb") as f:
                                q = 0
                                while q < min(size, cap):
                                    m = min(CHUNK, min(size, cap) - q)
                                    g = read_mem(h, base + q, m, buf)
                                    if not g:
                                        break
                                    f.write(buf.raw[:g])
                                    written += g
                                    q += g
                            hits.append({"base": base, "size": size, "prot": prot,
                                         "type": typ, "file": fname, "written": written,
                                         "t": round(time.time() - t0, 1)})
                            print(f"   *** 命中 0x{base:x}  大小 {size/1e6:.1f}MB "
                                  f"-> {fname} ({written/1e6:.1f}MB)")
                    p += got
            if hits:
                print(f"   累计命中: {len(hits)}")
                break
            time.sleep(max(0.0, args.interval - 0.0))
    except KeyboardInterrupt:
        print("已中断")
    finally:
        k32.CloseHandle(h)
        with open(os.path.join(outdir, "hits.json"), "w", encoding="utf-8") as f:
            json.dump(hits, f, indent=1)
        print(f"\n抓到 {len(hits)} 个堆 -> {outdir}")
        if not hits:
            print("本轮没有发现脚本明文。")
            print("如果游戏还停在启动器/登录界面，请先让它走到【选角界面】，再重新运行本工具。")
        else:
            print("\n下一步：把这个目录路径发回分析会话，")
            print("里面就是客户端解密后的脚本明文。")
        if args.pause:
            try:
                input("\n按回车关闭 ...")
            except EOFError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
