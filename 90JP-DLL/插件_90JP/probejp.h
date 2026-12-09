#ifndef VIB_PROBEJP_H
#define VIB_PROBEJP_H

#define PROBE_COUNT 13
#define PROBE_IDX_DMG 4            /* P4 = 取伤害函数(实机确认, → 命中通道) */

/* VEV_FONT(10) 与 FONT_FLAG_HIT(0x01) —— 与 common/vib_protocol.h 一致 */
#define VEV_FONT_TYPE 10
#ifndef FONT_FLAG_HIT
#define FONT_FLAG_HIT 0x01
#endif

/* 安装/卸载全部探针 hook(只计数, 不发事件)。安装前逐个校验签名。 */
int  probe_install(void);
void probe_uninstall(void);
/* collector 每 ~12ms 调用: 输出 [P] 日志; P4 转命中事件 */
void probe_flush(void);
int  probe_installed(void);

/* 汇编 stub 调用的 C 计数器 */
void __cdecl vib_plog(int idx);

#endif /* VIB_PROBEJP_H */
