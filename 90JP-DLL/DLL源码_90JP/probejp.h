#ifndef VIB_PROBEJP_H
#define VIB_PROBEJP_H

/* v1.1.5: 11 探针 = 原 10 + idx10 Boss 死亡震屏 0x01ECC6A0
 * (US sub_1E25D20(6000,30,1) 同构): 6 个调用点全部 push 30; push 6000, 且
 * 前置 [场景+0x140+0x704] BOSS 门禁. 写相机 +0x7EC/+0x7F0/+0x7F4.
 * → VEV_FINAL_KILL(17): BOSS 击杀专用信号(普怪不走它, §41.4 纠错后正解).
 * v1.1.2: 10 探针 = 原 9 + idx9 怪物死亡上报函数 0x01E0C570
 * (用户提供权威地址, VA 与 base+RVA 一致, 已反汇编验证: 入口 55 8B EC 6A FF
 * + [esi+0x258] 上报标记门禁 + push 0x210E 死亡上报 opcode; vtable 分发 372 槽)
 * → VEV_TARGET_DIE, 只在真怪物死亡上报时发, 彻底区分怪 vs 建筑。
 * v1.1.0: 9 探针 = 原 8 + idx8 赛季额外震屏 setter 0x01EC95E0
 * (AradSeasonShake.dll 静态证据包提供, JP/US 逐字节同构: 调用点 0x00B5D6F3
 * push 750/push 4; thiscall(scene, 振幅=[esp+4], 时长=[esp+8]); 振幅→+0x118/11C
 * 时长→+0x120)。
 * v1.0.9: 8 探针 = 原 7 + idx7 相机直接写 setter 0x01ECC100(US sub_1E25760 同构,
 * 词条震屏走它绕过 i5/i6; thiscall: this=相机, a1=词条标志字节(+0x7E5=2021 同值
 * 存活!), a2=强度 float)。log-only: 摸清词条震屏的真实参数再定 emit。 */
/* v0.9l: 7 探针 = v0.9k 5 锚点 + 震屏核心 idx5 + [shake screen] 收口 idx6
 * 接线: FONT/TARGET_DIE/FINAL_KILL/SHAKE_SCREEN 走 emit(限频+过滤);
 *       评分族走 collector 轮询(rank_dmg 0x1E797E0 / rank_level 0x1E76B00 /
 *       评分对象 [0x042F099C], 全部裸调门禁过字节签名后启用)。 */
#define PROBE_COUNT 11

/* VEV_FONT_TYPE = 过渡别名, 单源在 common/vib_protocol.h(VEV_FONT=10) */
#define VEV_FONT_TYPE VEV_FONT

/* 安装/卸载全部探针 hook(只记录, 不发事件)。安装前逐个校验签名。 */
int  probe_install(void);
void probe_uninstall(void);
/* collector 每 ~6ms 调用: 输出 [P]/[DMG]/[EVT] 日志; emit 总闸在 collector */
void probe_flush(void);

/* 参数采集 stub 调用(idx, this=原ecx, a1..a6=栈参) */
void __cdecl vib_ploga(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD a6);
/* v0.9k: cdecl 函数参数+返回地址采集(idx, this=0, a1..a5=栈参2..6, ret=返回地址)
 * 注意实参顺序: (idx, this, a1, a2, a3, a4, a5, retaddr) —— 与 PSTUBB push 顺序对应 */
void __cdecl vib_plogb(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD retaddr);

#endif /* VIB_PROBEJP_H */
