# 15_Combo_big 伤害字体定位(老版本 LMA1S x86)

> 目标:在 DNF 老版本(LMA1S-release, master.i64)定位 `Sprite/Common/Etc/Combo_big.img` 的注册与引用链。
> 数据库拷贝: `work\sa_combo_big.i64`(只读主库未动)。原始数据: `数据分析结果\sa_combo_big_result.txt`(三轮合并)。

## 结论(先行)

1. **【已证实】老版本 exe 中不存在 `Combo_big.img` 字符串/资源注册。** 全库 `idautils.Strings()` 枚举 + 全段原始字节扫描(`Combo_big`/`combo_big`/`COMBO_BIG`/`ComboBig`/`comboBig`/`COMBOBIG`/`Combo_Big` 等 8 种变体)均 **0 命中**;大小写不敏感 `combo` 全库仅 11 条,均与 Combo_big 无关(见地址表 [1])。
2. **【已证实】`Combo.img` 注册点**: 字符串 `Sprite/Common/Etc/Combo.img` @ `0x00999F3C`,唯一 xref 指令 `0x0042DF16`(属 `sub_42DCB0` UI 资源注册区)。注册模式即 `mov ecx, dword_B5B380; push <串>; call sub_8E7DD0`(thiscall),`Combo.img` 是 **sub_8E7DD0 注册序列的第 34 个(1-based)**(0x42DF16 之前调用计数 33,0x42DF1B 的 call 使计数到 34)。
3. **【已证实】字符串表紧凑排列中 Combo.img 的邻居**: -36 处 `Sprite/Common/Etc/CoolTimeEnd.img` @0x999F18(注册序号 35),+28 处 `Sprite/Interface/Community.img` @0x999F58。±0x200 邻域共 29 条全为 `Sprite/Interface/*` 与 `Sprite/Common/Etc/{CoolTimeEnd,CastingGage,Combo}.img`,无任何 big 变体。
4. **【已证实】伤害数字字体另有其主**: 真正与"数字字体"相关的资源是 `%sNumber.img`(@0x9FA914)、`%sNumber-gray.img`(@0x9FA900)、`Interface/mininumberset.img`(@0x99C4E8)、`%s/OptionalDamageRateHuman.ani`(@0x99CD9C)。
   - `%sNumber.img` / `%sNumber-gray.img` 的引用者在 `sub_5F2630`(`0x5F2743` / `0x5F276F`),前缀串 `Character/Gunner/Effect/Grenade/UI/`(@0x9FA950) → **手雷(爆弹)UI 的伤害数字字体**;
   - `mininumberset.img` 引用者在 `sub_45CFF0`(`0x45D12E`);
   - `OptionalDamageRateHuman.ani` 引用者在 `sub_46DEA0`(3 处,按 `test ecx, 100000h/200000h/400000h` 位标志选择,前缀 `Common/HitEffect/Animation`),属 HitEffect 伤害特效类。
5. **【推断】对伤害飘字 hook 的意义**: 老版本"命中飘出的伤害数字"不来自 Combo_big.img。可 hook 的注入点有两类:
   - 连击数 UI = `Combo.img`(注册序号 34),负责 combo 计数显示而非伤害数字;
   - 伤害数字字体 = `%sNumber.img` 系的 `sub_5F2630` / 小数字集 `sub_45CFF0`。
   - 若产品目标是"老版本呈现新版本式 Combo_big 大字体",需查 **NPK/SPR 数据包内 UI 路径配置**(`.nui`/`sprite.lst` 类),而不是 exe 字符串表;或确认该版本对应客户端实际资源文件名。

## 地址表

| 项 | 地址 | 说明 |
|---|---|---|
| `Sprite/Common/Etc/Combo.img` | @0x00999F3C | 【已证实】唯一 xref 0x42DF16;注册序号 34 |
| push Combo.img | 0x0042DF16 | sub_42DCB0 内,`push 999F3Ch` |
| call sub_8E7DD0(注册) | 0x0042DF1B | 第 34 次 sub_8E7DD0 调用 |
| this 来源 | 0x0042DF10 `mov ecx, ds:dword_B5B380` | 注册目标对象全局句柄 |
| 注册区函数 | sub_42DCB0 (0x42DCB0–0x42E3C1) | UI 资源注册表 |
| `CoolTimeEnd.img` | @0x999F18, push@0x42DF26 (序号 35) | Combo.img 前邻(字符串表 -36) |
| `Community.img` | @0x999F58, push@0x42DF06 (序号 33) | Combo.img 后邻(字符串表 +28) |
| `%sNumber.img` | @0x009FA914 → xref 0x5F2743 (sub_5F2630) | 手雷 UI 伤害数字字体(前缀 `Character/Gunner/Effect/Grenade/UI/`@0x9FA950) |
| `%sNumber-gray.img` | @0x009FA900 → xref 0x5F276F (sub_5F2630) | 灰色伤害数字 |
| `Interface/mininumberset.img` | @0x0099C4E8 → xref 0x45D12E (sub_45CFF0) | 界面小数字集 |
| `%s/OptionalDamageRateHuman.ani` | @0x0099CD9C → xref 0x46E396/CA/FE (sub_46DEA0) | 伤害率特效(位标志选择) |
| sub_8E7DD0 | 0x008E7DD0 | 字符串注册对象分配(operator new 0xB4 + 存 std::string) |
| sub_8E7C70 / sub_8E3E20 | 0x8E7C70 / 0x8E3E20 | UI 类型取元素 / 设 `this[37]`;均在 0x42E155–0x42E3AE 区间(字符串注册段之后,布局属性绑定,与注册序号无一一对应) |
| Combo_big 任何变体 | 不存在 | 【已证实】Strings() 0 命中 + 字节扫描 0 命中 |

## 调用链

```
sub_42DCB0 (UI 资源注册区, 0x42DCB0)
  0x42DCB?: operator new(0xB8) -> sub_8E8450(...) -> dword_B5B380(=this)
  ... (第 1..33 次) mov ecx,dword_B5B380; push <str_i>; call sub_8E7DD0
  0x42DF10  mov ecx, ds:dword_B5B380
  0x42DF16  push 0x999F3C          ; "Sprite/Common/Etc/Combo.img"   <- 第 34 个资源
  0x42DF1B  call sub_8E7DD0        ; 注册序号 34 (1-based)
  0x42DF26  push 0x999F18          ; CoolTimeEnd.img (第 35 个)
  ...
  0x42E155..0x42E3AE  sub_8E7C70(sub_8E3E20) 调用对: UI 属性/类型绑定(常量 0x4,0x1A,0x10,0x3,0x20,0x5,0x2F,0x22,0x33,0x13,0x14,0x12,0xB,0x23,0x38,0x11,0x19,0xE,0xC,0x9,0x2B,0x2C,0x3E,0x21 等,详见原始数据 [C])
```

伤害数字字体候选链(非 Combo 系):

```
sub_5F2630                   ; 手雷 UI 数字对象
  0x5F2739/0x5F2743  push "Character/Gunner/Effect/Grenade/UI/" (0x9FA950)
                      push "%sNumber.img"     (0x9FA914) -> 拼接加载
  0x5F276F            push "%sNumber-gray.img" (0x9FA900)
sub_45CFF0
  0x45D12A/0x45D12E   push 0Ch; push 0FFFFFFFFh; push "Interface/mininumberset.img" (0x99C4E8)
sub_46DEA0                                  ; HitEffect 伤害率特效
  0x46E391/0x46E3C5/0x46E3F9  push "Common/HitEffect/Animation" (0x99CFF0)
                              push "%s/OptionalDamageRateHuman.ani" (0x99CD9C)
                              ; test ecx,100000h / 200000h / 400000h 三态
```

## 证据摘录

1. **sub_8E7DD0 注册伪代码**(sa_ui1 已有,摘):
```c
int __thiscall sub_8E7DD0(_DWORD *this, const char *a2) {
  v9 = sub_8E5C40(*(this+2));           // 分配/取容器
  sub_402830(&v5, a2, strlen(a2));      // 构造 std::string
  sub_8E8890(v5);
  sub_8E03A0(&v9);                      // 写入容器
  return 1;
}
```
2. **Combo.img 注册点反汇编**(15_sa_combo_big3 实测):
```
0x0042DF10: mov     ecx, ds:dword_B5B380
0x0042DF16: push    999F3Ch ; "Sprite/Common/Etc/Combo.img"
0x0042DF1B: call    sub_8E7DD0
```
3. **Combo.img 唯一 xref 复核**: `XrefsTo(0x999F3C)` → 仅 `0x42DF16`(func sub_42DCB0)。运行期通过注册容器索引(序号 34)访问,字符串本身无第二引用。
4. **候选数字字体 xref 实测**:
```
str@0x009FA914 %sNumber.img:
  005F273E: push    9FA950h ; "Character/Gunner/Effect/Grenade/UI/"
  005F2743: push    9FA914h ; "%sNumber.img"
str@0x0099C4E8 Interface/mininumberset.img:
  0045D12A: push    0Ch
  0045D12C: push    0FFFFFFFFh
  0045D12E: push    99C4E8h ; "Interface/mininumberset.img"
```

## 证据分级

- 【已证实】全库无 Combo_big 变体(双通道枚举: Strings() + 原始字节扫描 8 变体)。
- 【已证实】Combo.img 注册位置/序号/唯一 xref/注册模式;相邻串列表。
- 【已证实】`%sNumber.img` 系、`mininumberset.img`、`OptionalDamageRateHuman.ani` 的存在与 xref 归属函数。
- 【推断】老版本伤害飘字数字的最终渲染走 `%sNumber.img` 系 / 小数字集(需结合 sub_5F2630/sub_45CFF0 的反编译进一步确认渲染路径)。
- 【待验证】Combo_big.img 在本版本中是否以 NPK 配置方式存在(不在 exe 字符串表;需查客户端 `sprite/Common/Etc/*.lst` 或 NPK 资源清单);新版本 exe 中它的注册点(供对照 hook 偏移)。

## 下一步建议

1. 反编译 `sub_5F2630` 与 `sub_45CFF0`,确认数字字体的创建/贴图/替换点(若目标是替换伤害数字外观,hook 候选)。
2. 反编译 `sub_46DEA0`(伤害率特效,3 态位标志)确认伤害飘字组合方式。
3. 若必须引入 Combo_big 风格大数字:查客户端 NPK 内 `Sprite/Common/Etc/Combo_big.img` 是否存在及其配置引用(新版本 exe 字符串表若有 `Combo_big` 可对照其注册序号/加载函数,把 hook 逻辑移植回老版本 `sub_42DCB0` 注册序号 34 位置)。
4. 如需直接改老版本:可在 sub_42DCB0 中 Combo.img(序号 34)之后追加一条 `mov ecx,dword_B5B380; push <新串地址>; call sub_8E7DD0` 注册(需先在数据段造字符串),但伤害数字渲染仍走 Number 系路径,应优先 hook `sub_5F2630`。

---
产物:
- 原始数据: `E:\LX\DfoVibration_OLD\数据分析结果\sa_combo_big_result.txt`(三轮合并 359 行)
- 本报告: `E:\LX\DfoVibration_OLD\docs\阶段报告\15_combo_big伤害字体定位.md`
- 脚本: `E:\LX\DfoVibration_OLD\IDA分析脚本\15_sa_combo_big.py` / `15_sa_combo_big2.py` / `15_sa_combo_big3.py`
- 工作拷贝: `E:\LX\DfoVibration_OLD\work\sa_combo_big.i64`(可复用)