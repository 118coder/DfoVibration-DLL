#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
纯字节定位引擎：不依赖 IDA DB，直接在 PE 原始字节上跑已验证的 R-10/R-11/R-4/R-1 规律。
用法: python scan_raw.py <exe_path> <tag>
输出: out3/<tag>_raw.json + 终端摘要
"""
import struct, json, sys, os, collections

SETTLE = ["VICTORY_UP_LOOP","DEFEAT_DOWN_LOOP","RESULT_COME","RANK_UP",
          "RESULT_SCORE_UP_LOOP","R_STAGE_FINALE","R_HK2_1GOOD","R_HK2_2GOOD",
          "R_HK2_3GOOD","R_ALL_KILL","R_FAINT"]
BROAD  = ["HK_STYLE","HK_TECHNIC","HK_ATTACKED"]

SIG_DMGFONT = bytes.fromhex("558BEC6AFF68")           # +4 any +64A1
SIG_CAMSHAKE = bytes.fromhex("558BEC8B450C53")          # 7B, 后续 8B5D08 568BF1

def load(path):
    d=open(path,'rb').read()
    e=struct.unpack_from('<I',d,0x3C)[0]
    magic=struct.unpack_from('<H',d,e+24)[0]
    n=struct.unpack_from('<H',d,e+6)[0]
    osz=struct.unpack_from('<H',d,e+20)[0]
    if magic==0x20b:
        base=struct.unpack_from('<Q',d,e+24+24)[0]
    else:
        base=struct.unpack_from('<I',d,e+24+28)[0]
    secs=[]
    for i in range(n):
        o=e+24+osz+i*40
        nm=d[o:o+8].rstrip(b'\0').decode('latin1')
        vs,va,rs,ra=struct.unpack_from('<IIII',d,o+8)
        secs.append({"name":nm,"va":base+va,"vs":vs,"ra":ra,"rs":rs})
    return d,base,secs

def off_of(va,base,secs):
    r=va-base
    for s in secs:
        if s["va"]-base <= r < s["va"]-base+max(s["vs"],s["rs"]):
            return s["ra"]+(r-(s["va"]-base))
    return None

def va_of(o,base,secs):
    for s in secs:
        if s["ra"]<=o<s["ra"]+s["rs"]:
            return s["va"]+(o-s["ra"])
    return None

def is_code_va(va,base,secs):
    for s in secs:
        if s["name"].lower() in (".text","nsn") and s["va"]<=va<s["va"]+s["vs"]:
            return True
    return False

def find_strings(d,base,secs,needle,limit=6):
    out=[]
    for enc in ("ascii","utf-16-le"):
        b=needle.encode(enc); st=0
        while len(out)<limit:
            i=d.find(b,st)
            if i<0: break
            v=va_of(i,base,secs)
            if v is not None: out.append({"va":v,"off":i,"enc":enc})
            st=i+1
    return out

def refs_to_imm(d,base,secs,va,limit=40):
    """找所有 push imm32 (68 xxxxxxxx) 直接引用 va 的位置"""
    pat=b'\x68'+struct.pack('<I',va)
    out=[]; st=0
    while len(out)<limit:
        i=d.find(pat,st)
        if i<0: break
        v=va_of(i,base,secs)
        if v is not None and is_code_va(v,base,secs): out.append({"ref_va":v,"off":i})
        st=i+1
    return out

def first_call_after(d,base,secs,off,maxb=80):
    """从引用点往后扫第一条 E8 rel32 / FF 15 调用，返回目标 VA"""
    i=off+5  # 跳过 push imm32
    end=min(len(d),off+maxb)
    n=0
    while i<end and n<30:
        if d[i]==0xE8:
            rel=struct.unpack_from('<i',d,i+1)[0]
            tgt=(va_of(i,base,secs) or 0)+5+rel
            return {"kind":"E8","target":tgt,"at":va_of(i,base,secs),"dist":i-off}
        if d[i]==0xFF and i+1<end and d[i+1] in (0x15,0x10):
            return {"kind":"FF","at":va_of(i,base,secs),"dist":i-off}
        if d[i] in (0xC3,0xC2):  # ret = 结束
            return None
        i+=1; n+=1
    return None

def func_start(d,base,secs,va,maxback=2048):
    """从地址向前找最近的 stdcall/cdecl prologue 55 8B EC"""
    o=off_of(va,base,secs)
    if o is None: return None
    st=max(0,o-maxback)
    i=d.rfind(b'\x55\x8b\xec',st,o+1)
    if i<0: return None
    return va_of(i,base,secs)

def func_size(d,base,secs,fva,maxscan=8192):
    o=off_of(fva,base,secs)
    if o is None: return None
    i=o; end=min(len(d),o+maxscan)
    while i<end:
        if d[i]==0xC3: return i-o+1
        if d[i]==0xC2 and i+2<end: return i-o+3
        i+=1
    return None

def scan_sig(d,base,secs,sig,limit=200):
    out=[]; st=0
    while len(out)<limit:
        i=d.find(sig,st)
        if i<0: break
        v=va_of(i,base,secs)
        if v is not None and is_code_va(v,base,secs): out.append(v)
        st=i+1
    return out

def main(path,tag):
    d,base,secs=load(path)
    res={"tag":tag,"file":path,"base":hex(base),"image_size":len(d),
         "sections":[{"name":s["name"],"va":hex(s["va"])} for s in secs]}
    # ---- R-10: 结算串 -> SENDER ----
    vote=collections.Counter(); detail=[]
    for nd in SETTLE:
        for s in find_strings(d,base,secs,nd,4):
            for r in refs_to_imm(d,base,secs,s["va"],8):
                c=first_call_after(d,base,secs,r["off"])
                if c and c.get("kind")=="E8":
                    vote[c["target"]]+=1
                    detail.append({"str":nd,"str_va":hex(s["va"]),"ref":hex(r["ref_va"]),
                                   "call":hex(c["target"]),"dist":c["dist"]})
    if vote:
        tgt,cnt=vote.most_common(1)[0]
        res["SENDER"]={"va":hex(tgt),"rva":hex(tgt-base),"votes":cnt,
                       "distinct_strings":len(set(x["str"] for x in detail if x["call"]==hex(tgt))),
                       "detail":detail[:30],
                       "conf":"高" if cnt>=3 else "中"}
    # ---- R-11: HK 串 -> BROADCAST ----
    bvote=collections.Counter(); bdet=[]
    for nd in BROAD:
        for s in find_strings(d,base,secs,nd,4):
            for r in refs_to_imm(d,base,secs,s["va"],8):
                # 向前找多个 prologue，取能覆盖引用点且函数体 >=400B 的最小那个
                ro=off_of(r["ref_va"],base,secs)
                if ro is None: continue
                st=max(0,ro-4096); found=None
                pos=ro
                while True:
                    i=d.rfind(b'\x55\x8b\xec',st,pos)
                    if i<0: break
                    v=va_of(i,base,secs)
                    sz=func_size(d,base,secs,v) if v is not None else None
                    if sz and sz>=400 and i+sz>ro:
                        found=(v,sz); break
                    pos=i
                if found:
                    f,sz=found
                    bvote[f]+=1
                    bdet.append({"str":nd,"str_va":hex(s["va"]),"ref":hex(r["ref_va"]),"func":hex(f),"size":sz})
    if bvote:
        tgt,cnt=bvote.most_common(1)[0]
        res["BROADCAST"]={"va":hex(tgt),"rva":hex(tgt-base),"votes":cnt,
                          "distinct_strings":len(set(x["str"] for x in bdet if x["func"]==hex(tgt))),
                          "size":func_size(d,base,secs,tgt),"detail":bdet[:20],
                          "conf":"高" if len(set(x["str"] for x in bdet if x["func"]==hex(tgt)))>=2 else "中"}
    # ---- R-4: CAMSHAKE 7字节签名 ----
    cs=scan_sig(d,base,secs,SIG_CAMSHAKE)
    cand=[]
    for v in cs:
        sz=func_size(d,base,secs,v)
        if sz and 60<=sz<=100:
            # 检查双字段对模式: 附近应有 mov [reg+disp],eax 两次
            o=off_of(v,base,secs)
            seg=d[o:o+sz]
            full = seg[:15]==bytes.fromhex("558BEC8B450C538B5D088B F1578DBE".replace(" ",""))
            cand.append({"va":hex(v),"size":sz,"bytes":seg[:16].hex(' '),"full_tpl":full})
    res["CAMSHAKE_candidates"]=cand
    # ---- R-1: DMGFONT SEH 序言 ----
    ds=scan_sig(d,base,secs,SIG_DMGFONT)
    dc=[]
    for v in ds:
        o=off_of(v,base,secs)
        if o is None: continue
        # 验证 +10 处是 64 A1 00 00 00 00 (SEH)
        if d[o+10:o+15]!=b'\x64\xa1\x00\x00\x00': continue
        sz=func_size(d,base,secs,v)
        if sz and 600<=sz<=1300:
            pct_refs=0
            for nd in ("%d",):
                for ps in find_strings(d,base,secs,nd,80):
                    rr=refs_to_imm(d,base,secs,ps["va"],200)
                    for x in rr:
                        if off_of(v,base,secs) <= x["off"] < off_of(v,base,secs)+sz:
                            pct_refs+=1
            dc.append({"va":hex(v),"size":sz,"bytes":d[o:o+16].hex(' '),"pct_refs":pct_refs})
    res["DMGFONT_candidates"]=dc
    os.makedirs("out3",exist_ok=True)
    json.dump(res,open("out3/%s_raw.json"%tag,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    # 摘要
    print("=====",tag,"base",hex(base))
    for k in ("SENDER","BROADCAST"):
        if k in res:
            x=res[k]; print("  %-10s %s rva=%s votes=%s strings=%s size=%s %s"%(
                k,x["va"],x["rva"],x["votes"],x["distinct_strings"],x.get("size","-"),x["conf"]))
    for k in ("CAMSHAKE_candidates","DMGFONT_candidates"):
        x=res[k]; print("  %s: %d 个"%(k,len(x)))
        for c in x[:8]: print("     ",c)

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
