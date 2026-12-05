# -*- coding: utf-8 -*-
"""离线解密评分文字 dstr key (v7 文档算法), 标定背击/破招"""
import idaapi, idautils, idc, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_dstr2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def rd_dword(ea):
    return ida_bytes.get_dword(ea)

def rd_word(ea):
    return ida_bytes.get_word(ea)

def rd_byte(ea):
    return ida_bytes.get_byte(ea)

def decrypt(key_ptr):
    """模拟 nkpi_key_unwrap (v7 文档)"""
    try:
        if key_ptr == 0:
            return None
        w0 = rd_word(key_ptr)
        if w0 == 11425:
            # 明文直接跟在后面 (a1+2)
            out = []
            ea = key_ptr + 2
            for _ in range(64):
                c = rd_word(ea)
                if c == 0:
                    break
                out.append(chr(c))
                ea += 2
            return "".join(out)
        # 加密: 按 sub_2C64C90 算法
        v7 = rd_byte(key_ptr + 1) & 0xFE
        data_len = 2 * (rd_word(key_ptr + 1) ^ (v7 | (v7 << 7)))
        key = v7 | 0x9A714CA0
        out_bytes = []
        ea = key_ptr
        i = 0
        while i + 4 <= data_len:
            d = rd_dword(ea)
            out = key ^ d
            out_bytes.append(out & 0xFFFFFFFF)
            key = (out + 65599 * key) & 0xFFFFFFFF
            ea += 4
            i += 4
        while i < data_len:
            b = rd_byte(ea)
            out = key ^ b
            out_bytes.append(out & 0xFF)
            key = (out + 263 * key) & 0xFFFFFFFF
            ea += 1
            i += 1
        # 转 UTF-16LE
        raw = bytearray()
        for b in out_bytes:
            raw.append(b & 0xFF)
            raw.append((b >> 8) & 0xFF)
        s = raw.decode('utf-16-le', errors='replace')
        return s[:64]
    except Exception as e:
        return f"<err {e}>"

KEYS = [0x39A72AC, 0x39A7290, 0x39A72C8, 0x39A732C, 0x39A7388,
        0x39A73BC, 0x39A73E0, 0x39A7418, 0x39A7434, 0x39A7454, 0x39A7488]

w("##### 评分文字 dstr key 解密 #####")
for i, store in enumerate(KEYS):
    kp = rd_dword(store)
    if kp == 0:
        w(f"  key[{i}] store=0x{store:X} ptr=0 (空)")
        continue
    txt = decrypt(kp)
    w(f"  key[{i}] store=0x{store:X} ptr=0x{kp:X} = {txt}")

log.close()
print("DONE")
