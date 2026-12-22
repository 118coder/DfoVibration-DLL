#ifndef ARAD_USER_PLUGIN_H
#define ARAD_USER_PLUGIN_H
/* ============================================================
 * ARAD (90JP) 官方插件 ABI —— 依据客户端内教程复刻
 * ============================================================
 * 出处: <客户端>\AradServer\启动器\desktop\desktop\Tutorials\
 *         dll-development.md  §4 初始化与关闭
 *
 * 规则(教程原文要点):
 *   - x86 C ABI, 成对导出 AradPluginInitializeV1 / AradPluginShutdownV1
 *   - 返回 0 = 完成, 其他值 = Windows 错误码
 *   - 初始化在 LoadLibraryExW 返回后调用; 后台线程/配置读取放在这里
 *   - 关闭最多等 5000ms; 关闭失败必须保留代码映射, 不强行释放
 *   - DllMain 只做最少工作, 不创建/等待线程, 不加载其他模块
 *   - 不能跨边界传 STL 或抛异常; 日志文本 UTF-8, 所有权由公共头明确
 *
 * ⚠ 教程要求的 patchs/arad_user_plugin.h 未随客户端发布, 本文件是
 *   按教程文字复刻的"最小可用版本"。函数签名(下表)是硬约束, 已与
 *   已发布的 AradRapidFire.dll 导出名逐一核对一致。
 *   若 AradRapidFire 源码可得, 应以它为准逐字段核对 AradPluginHostV1。
 * ============================================================ */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ARAD_PLUGIN_ABI_V1   1u

/* 日志级别(推测; 教程只规定文本 UTF-8 + 所有权由公共头明确) */
enum {
    ARAD_LOG_DEBUG = 0,
    ARAD_LOG_INFO  = 1,
    ARAD_LOG_WARN  = 2,
    ARAD_LOG_ERROR = 3,
};

/* 宿主回调表 —— 结构体字段顺序/大小是 ABI, 必须与发布版一致。
 * 这里只声明我们实际会调用的成员; 为强制检查起见先看 struct_size。 */
typedef struct AradPluginHostV1 {
    uint32_t struct_size;      /* 宿主填 = sizeof(AradPluginHostV1) */
    uint32_t abi_version;      /* 宿主填 = ARAD_PLUGIN_ABI_V1 */

    /* 日志: text 为 UTF-8, 生命周期仅限本次调用 */
    void (__cdecl *log)(uint32_t level, const char *text);

    /* 宿主模块句柄(ARAD.exe)与桥模块句柄, 便于插件做自身定位 */
    void *host_module;
    void *bridge_module;

    /* 客户端根目录(UTF-8, 无尾斜杠) */
    const char *client_dir;

    /* 预留: 后续版本可能新增, 插件必须按 struct_size 判断可用性 */
    void *reserved[8];
} AradPluginHostV1;

typedef uint32_t (__cdecl *PFN_AradPluginInitializeV1)(const AradPluginHostV1 *host);
typedef uint32_t (__cdecl *PFN_AradPluginShutdownV1)(uint32_t timeout_ms);

#ifdef __cplusplus
}
#endif
#endif /* ARAD_USER_PLUGIN_H */
