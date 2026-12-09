# ijl15 代理（vib-pluginhost）— 快速上手

> 完整规范见同目录《规范文档.md》（权威版本在 `DfoVibration_90CN\开发文档\ijl15代理规范_vib-pluginhost_20260917.md`）。

## 这是什么

90CN 客户端静态导入 `ijl15.dll`（序号 2/3/5），它是进程启动期唯一稳定的自加载入口。
本包的自写代理**逐位复刻**服务端原版代理的行为（转发真 IJL 六导出 + 加载 90CN.dll），
并把"加载 90CN.dll"升级为 **ini 插件列表驱动**——以后装新 DLL 只需在 ini 加一行，永不再编译。

## 三步上手

```bat
:: 1) 构建（LLVM-MinGW x86，需与震动 DLL 同款工具链）
cd src  && cmd //c build_proxy.bat        :: 产出 ..\..\release\ijl15.dll? 见 bat 内 OUT 路径

:: 2) 验证（必须全 PASS）
python verify\verify_ijl15_proxy.py [dll路径]

:: 3) 部署（确认 DNF.exe 未运行）
copy /Y bin\ijl15.dll       <游戏目录>\
copy /Y bin\ijl15_plugins.ini <游戏目录>\
```

启动游戏后看 `<游戏目录>\ijl15_proxy.log`：应有 `proxy build=vib-pluginhost-1` →
`real IJL ordinal=1..6`（六个地址应为 0x6002b110/0x60028a60/0x600291f0/0x60029be0/0x6002a700/0x6002b120，
与原版日志逐位一致）→ 各 `plugin[N] loaded` → `proxy attach done`。

## 装新 DLL（零编译）

编辑游戏目录 `ijl15_plugins.ini`，在 `[plugins]` 节加一行：

```ini
[plugins]
1=90CN.dll
2=DfoVibration.dll
3=你的新DLL.dll
```

规则：按文件顺序加载；失败只记日志不影响游戏；**90CN.dll 必须保留**（否则私服补丁功能缺失，代理会打 warn）。

## 回退（30 秒）

确认游戏未运行后，用 `reference\original_ijl15.dll`（服务端原版，md5 `e9365dd7`）覆盖游戏目录 `ijl15.dll`。
原版行为 = 只挂 90CN.dll，其余 DLL 回到由宿主 auto_inject 注入（同样可用）。

## 目录结构

```
src\       代理源码（proxy.c / proxy_thunks.s / ijl15.def / build_proxy.bat）
verify\    字节级验证脚本（导出表/thunk/导入表/基重定位/关键串）
smoke\     32 位冒烟测试宿主源码（64 位进程加载不了 32 位 DLL，WinError 193）
bin\       成品 ijl15.dll（md5 20c9ee58，稳定版）+ 示例 ijl15_plugins.ini
reference\ 服务端原版代理（md5 e9365dd7，行为基准与回退件）
规范文档.md  硬约束/验证清单/踩坑实录/关键事实存档
```

## 改代码前必读

《规范文档.md》第三节十一条硬约束——导出面不可变、thunk 用显式 `FF 25` 字节、导入表只许 kernel32、
加载失败永不阻断。改完走"构建→验证→部署→入库"四步闭环，一次只改一个变量。
