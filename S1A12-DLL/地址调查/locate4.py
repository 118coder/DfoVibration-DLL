#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯字节四通道定位：入口签名 + 函数体大小 + 调用者数 + 全局簇"""
import struct, json, sys, os, collections

def load(path):
    d=open(path,'rb').read()
    e=struct.unpack_from('<I',d,0x3C)[0]
    n=struct.unpack_from('<H',d,e+6)[0]; osz=struct.unpack_from('<H',d,e+20)[0]
    base=struct.unpack_from('<I',d,e+24+28)[0]
    S=[]
    for i in range(n):
        o=e+24+osz+i*40
        nm=d[o:o+8].rstrip(b'\0').decode('latin1')
        vs,va,rs,ra=struct.unpack_from('<IIII',d,o+8)
        S.append({"n":nm,"v":base+va,"vs":vs,"r":ra,"rs":rs})
    return d,base,S

def va_of(o,B,S):
    for s in S:
        if s["r"]<=o<s["r"]+s["rs"]: return s["v"]+(o-s["r"])
    return None

def off_of(v,B,S):
    for s in S:
        if s["v"]<=v<s["v"]+s["vs"]: return s["r"]+(v-s["v"])
    return None

def code_range(S):
    return [(s["v"],s["v"]+s["vs"],s["r"]) for s in S if s["n"].lower() in (".text","nsn")]

def build_callers(d,B,S):
    """一次扫描，统计每个 target 被 E8 调用的次数 + 调用点"""
    cnt=collections.Counter(); sites=collections.defaultdict(list)
    cr=code_range(S)
    for i in range(0,len(d)-5):
        if d[i]!=0xE8: continue
        # 快速判断 i 是否在代码节区
        va=None
        for vs,ve,ra in cr:
            if ra<=i<ra+(ve-vs): va=vs+(i-ra); break
        if va is None: continue
        rel=struct.unpack_from('<i',d,i+1)[0]
        tgt=va+5+rel
        cnt[tgt]+=1
        if len(sites[tgt])<8: sites[tgt].append(va)
    return cnt,sites

def func_size(d,B,S,fva):
    """用 ret 检测，跳过明显的 C3 数据（要求后面跟对齐或常见字节）"""
    o=off_of(fva,B,S)
    if o is None: return None
    end=min(len(d),o+9000)
    i=o+8
    while i<end:
        if d[i]==0xC3:
            return i-o+1
        if d[i]==0xC2 and i+2<end:
            return i-o+3
        i+=1
    return None

def sig_match(d,o,sig):
    if o<0 or o+len(sig)>len(d): return False
    return d[o:o+len(sig)]==sig

def find_sig(d,B,S,sig,limit=400):
    out=[];st=0
    while len(out)<limit:
        i=d.find(sig,st)
        if i<0:break
        v=va_of(i,B,S)
        if v is not None:
            incode=any(vs<=v<ve for vs,ve,_ in code_range(S))
            if incode: out.append((v,i))
        st=i+1
    return out

def glob_refs(d,B,S,v,sz):
    """函数体内引用的全局变量地址（mov r32,[imm32] / mov [imm32],r32 / push imm32 等）"""
    o=off_of(v,B,S)
    if o is None: return set()
    refs=set(); seg=d[o:o+sz]
    j=0
    while j<len(seg)-5:
        b=seg[j]
        if b in (0xA1,0xA3) and j+5<=len(seg):  # mov eax,[imm] / mov [imm],eax
            a=struct.unpack_from('<I',seg,j+1)[0]
            if any(s["v"]<=a<s["v"]+s["vs"] for s in S if s["n"] in (".data",".rdata","nsn")): refs.add(a)
        if b in (0x8B,0x89,0x8D) and j+6<=len(seg) and seg[j+1] in (0x0D,0x15,0x05):
            a=struct.unpack_from('<I',seg,j+2)[0]
            if any(s["v"]<=a<s["v"]+s["vs"] for s in S if s["n"] in (".data",".rdata","nsn")): refs.add(a)
        j+=1
    return refs

def cluster_score(refs):
    """R-2: {X-0x78, X+0x14, X+0x18, X+0x1C, X+0x20, X+0x24}"""
    for x in refs:
        need=[x-0x78,x+0x14,x+0x18,x+0x1C,x+0x20,x+0x24]
        hit=sum(1 for a in need if a in refs)
        if hit>=4: return hit,x
    return 0,None

def locate(path,tag):
    d,B,S=load(path)
    cnt,sites=build_callers(d,B,S)
    out={"tag":tag,"base":hex(B),"file":path}
    # ---- SENDER: 55 8B EC 8B 45 08 56 57 (或 55 8B EC 56 8B 75 08) ----
    sc=[]
    for sig in (bytes.fromhex("558BEC8B45085657"), bytes.fromhex("558BEC568B750885F6")):
        for v,i in find_sig(d,B,S,sig):
            sz=func_size(d,B,S,v)
            if sz and 45<=sz<=90:
                sc.append((cnt[v],v,sz,sig.hex(' ')))
    sc.sort(reverse=True)
    out["SENDER"]=[{"va":hex(v),"cl":c,"size":z,"sig":g} for c,v,z,g in sc[:6]]
    # ---- BROADCAST: 55 8B EC 83 EC 0C 8B 45 08 53 56 ----
    bc=[]
    for sig in (bytes.fromhex("558BEC83EC0C8B45085356"), bytes.fromhex("558BEC83EC108B45085356")):
        for v,i in find_sig(d,B,S,sig):
            sz=func_size(d,B,S,v)
            if sz and 700<=sz<=1600:
                bc.append((cnt[v],v,sz,sig.hex(' ')))
    bc.sort(reverse=True)
    out["BROADCAST"]=[{"va":hex(v),"cl":c,"size":z,"sig":g} for c,v,z,g in bc[:6]]
    # ---- CAMSHAKE: 完整模板优先 ----
    cc=[]
    for sig in (bytes.fromhex("558BEC8B450C538B5D088B F1578DBE".replace(" ","")),
                bytes.fromhex("558BEC8B450C53")):
        for v,i in find_sig(d,B,S,sig):
            sz=func_size(d,B,S,v)
            if sz and 65<=sz<=100:
                full=sig[:15]==bytes.fromhex("558BEC8B450C538B5D088BF1578DBE")
                cc.append((1 if full else 0,cnt[v],v,sz,sig.hex(' ')))
    cc.sort(reverse=True)
    out["CAMSHAKE"]=[{"va":hex(v),"cl":c,"size":z,"sig":g,"full":bool(f)} for f,c,v,z,g in cc[:8]]
    # ---- DMGFONT: SEH 序言 + 全局簇 ----
    dc=[]
    sig=bytes.fromhex("558BEC6AFF68")
    for v,i in find_sig(d,B,S,sig):
        o=off_of(v,B,S)
        if o is None: continue
        if d[o+10:o+15]!=b'\x64\xa1\x00\x00\x00': continue
        sz=func_size(d,B,S,v)
        if sz and 600<=sz<=1100:
            refs=glob_refs(d,B,S,v,sz)
            hs,x=cluster_score(refs)
            dc.append((hs,cnt[v],v,sz,x))
    dc.sort(reverse=True)
    out["DMGFONT"]=[{"va":hex(v),"cl":c,"size":z,"cluster":h,"X":hex(x) if x else None} for h,c,v,z,x in dc[:8]]
    os.makedirs("out3",exist_ok=True)
    json.dump(out,open("out3/%s_loc4.json"%tag,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("=====",tag)
    for k in ("SENDER","BROADCAST","CAMSHAKE","DMGFONT"):
        print(" ",k)
        for c in out[k]: print("   ",c)

if __name__=="__main__":
    locate(sys.argv[1],sys.argv[2])
