# 脚本字段数据字典

> 由 `tools/field_dictionary.py` 从 `out/pvf_parsed/*.json` 全量统计生成。
> 这里记录的是**观测**：字段在本版本数据里实际装的是什么（个数、类型、取值域、
> 最常见取值、字符串表解析结果），**不是**推断它的游戏含义。

## 装备 `.equ`（40,435 个文件，203 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `equipment type` | 40,289 | 2 | str/int | 0 … 24（17 个不同值） |
| `name` | 40,284 | 1 | ref/str | `비노슈 머리장식`、`익스펠러 좌수`、`익스펠러 헤드`<br>例：`(旧) 碎裂的水晶胸坠` |
| `attach type` | 39,986 | 1 | str | `[trade]`、`[sealing]`、`[free]` |
| `usable job` | 39,985 | 1,2 | str | `[all]`、`[swordman]`、`[fighter]` |
| `name2` | 39,962 | 1,2 | ref/str | `Growing Adventurer's Weapon`、`Event Goldgoblin Perm Wig`、`Event Greengoblin Perm Wig`<br>例：`Cracked Crystal Brooch` |
| `icon` | 39,962 | 2 | str/int | 0 … 428（410 个不同值） |
| `move wav` | 39,942 | 1,2,3 | str/int | -9 … 90（14 个不同值） |
| `grade` | 39,770 | 1 | int | 0 … 72（70 个不同值） |
| `minimum level` | 33,072 | 1 | int | 0 … 70（62 个不同值） |
| `rarity` | 23,549 | 1 | int | 0 … 5（6 个不同值） |
| `weight` | 22,734 | 1 | int | 0 … 6000（41 个不同值） |
| `sub type` | 22,698 | 1 | int | 0 … 5（6 个不同值） |
| `variation` | 22,664 | 2 | int | 0 … 122（119 个不同值） |
| `layer variation` | 22,306 | 4,5 | str/int | 3 … 9090（60 个不同值） |
| `field image` | 22,134 | 2 | str/int | 0 … 40（28 个不同值） |
| `cool time` | 22,078 | 1 | int | 0 … 10000（2 个不同值） |
| `value` | 21,818 | 1 | int | 0 … 5e+06（408 个不同值） |
| `item group name` | 21,742 | 1 | str | `ring`、`amulet`、`wrist` |
| `physical attack` | 18,125 | 1,2 | int | 1 … 111（87 个不同值） |
| `magical attack` | 17,414 | 1,6,2 | int/str | 1 … 111（83 个不同值） |
| `repair price` | 17,327 | 1 | int | 588 … 108864（272 个不同值） |
| `avatar type select` | 16,549 | 22,15,10 | int/str | 0 … 720000（56 个不同值） |
| `anti evil` | 16,538 | 1 | int | 1 … 171（79 个不同值） |
| `durability` | 16,474 | 1 | int | 0 … 75（36 个不同值） |
| `avatar select ability` | 15,940 | 15,12,18 | str/int/float | -2 … 14000（133 个不同值） |
| `basic explain` | 13,393 | 1,6,5 | ref/str | ``攻击时，`、`参与寻找男格斗活动获得的奖励。`、`(该武器将在2011年12月31日凌晨24点全部删除)``<br>例：`地下城稀有装备掉落率 +6%% (每增加一名穿戴同装备的队员 +2%%)\n地下城神器装备掉落率 +3%% (每增加一名穿戴同装备的队员 +1%%)` |
| `skill data up` | 11,522 | 14,28,7 | str/int/float | -20000 … 1e+06（209 个不同值） |
| `equipment physical defense` | 11,249 | 2 | int | 4 … 4740（553 个不同值） |
| `part set index` | 11,187 | 1,2,3 | int/str | 0 … 6361（148 个不同值） |
| `magical defense` | 8,871 | 1,6,7 | int/str | -43 … 111（79 个不同值） |
| `price` | 8,565 | 1 | int | 0 … 960000（396 个不同值） |
| `flavor text` | 8,560 | 1,8,9 | ref/str | `<3倍袖珍罐活动>`、`<DNF三周年生日派对>`、`<升级送豪礼活动>`<br>例：`    收集[异界的记忆碎片]可以对2期勇者装备进行改造， 提升装备的基本攻击力、 防御力、 基本属性和抗魔值； Lv65以上的角色可以穿戴。 (需消耗杜罗西处出售的勇者装备改造券)` |
| `hp max` | 8,328 | 1,4 | int/str | -500 … 550（136 个不同值） |
| `mp regen speed` | 8,272 | 1,3 | int/str | 1 … 25（20 个不同值） |
| `mp max` | 8,268 | 1,4,3 | int/str | -300 … 500（110 个不同值） |
| `attack speed` | 7,879 | 1,3 | int/str | -130 … 150（40 个不同值） |
| `hit recovery` | 7,749 | 1,4,3 | int/str | 2 … 200（34 个不同值） |
| `physical defense` | 6,734 | 1,6,3 | int/str | -43 … 111（79 个不同值） |
| `emancipate` | 6,305 | 1,0 | ref | `<3::emancipate_explain_310026>`、`<3::emancipate_explain_310028>`、`<3::emancipate_explain_310029>`<br>例：`魔防小幅增加\n属性小幅增加\n抗魔值 +10\n每分钟MP恢复量 +3\n物理暴击率 +1%%\n魔法暴击率 +1%%` |
| `equipment physical attack` | 5,750 | 2,1 | int | 1 … 891（605 个不同值） |
| `equipment magical attack` | 5,741 | 2 | int | 1 … 809（570 个不同值） |
| `stuck` | 5,130 | 1,3,4 | int/str/float | -100 … 5（10 个不同值） |
| `physical critical hit` | 5,078 | 1,3 | int/float/str | -2 … 100（18 个不同值） |
| `explain` | 5,013 | 1,6,8 | ref/str | `2008年国庆节活动专用装扮`、`施放技能时，`、`效果持续30秒。`<br>例：`explain_26502` |
| `equipment magical defense` | 4,964 | 2,4 | int | 10 … 6240（251 个不同值） |
| `set item master` | 4,417 | 1,2,3 | int/str | -1 … 2.74299e+06（866 个不同值） |
| `creation rate` | 4,388 | 1 | int | 0 … 1000（13 个不同值） |
| `cast speed` | 3,939 | 1,3,4 | int/str | -80 … 120（23 个不同值） |
| `move speed` | 3,844 | 1,3,4 | int/str | -20 … 100（16 个不同值） |
| `magical critical hit` | 3,818 | 1,3 | int/float/str | -2 … 100（12 个不同值） |
| `need material` | 3,225 | 2,3,4 | int/str | 1 … 2.74921e+06（48 个不同值） |
| `input` | 2,502 | 2 | int | 25 … 3293（5 个不同值） |
| `output` | 2,502 | 2 | int | 1 … 830059（2,501 个不同值） |
| `emancipate explain` | 2,502 | 2,3,1 | str/ref/int | 2 … 5（2 个不同值）<br>例：`魔防小幅增加\n属性小幅增加\n抗魔值 +10\n每分钟MP恢复量 +3\n物理暴击率 +1%%\n魔法暴击率 +1%%` |
| `skill levelup` | 2,491 | 6,3,12 | int/str | 1 … 188（153 个不同值） |
| `inventory limit` | 2,312 | 1 | int | 0 … 20000（18 个不同值） |
| `animation job` | 2,065 | 1 | str | `[fighter]`、`[gunner]`、`[at fighter]` |
| `if` | 1,918 | 0,7,10 | int/str | -160 … 3（4 个不同值） |
| `stuck resistance` | 1,910 | 1,3,4 | int/str | -10 … 80（12 个不同值） |
| `then` | 1,865 | 0 |  | — |
| `avatar func filter` | 1,810 | 1,2,0 | int/str | 0 … 6（3 个不同值） |
| `icon mark` | 1,639 | 2 | str/int | 4 … 36（19 个不同值） |
| `force result item rule` | 1,294 | 2,3 | int/str/float | 0 … 2504（13 个不同值） |
| `image packs` | 1,172 | 3,1,2 | str/int | 7 … 7（1 个不同值） |
| `set name` | 1,160 | 1,2 | ref/str | `<3::set_name_20122>`、`<3::set_name_20120>`、`<3::set_name_20121>`<br>例：`传承 : 神圣的幻魔精灵首饰` |
| `jump power` | 1,087 | 1 | int | -10 … 50（10 个不同值） |
| `set item` | 1,027 | 5,8,1 | int/str | 10020 … 2.74309e+06（5,113 个不同值） |
| `set ability` | 957 | 0,2 | str | `[/set`、`ability]]`、`ability]��` |
| `detail explain` | 883 | 1 | ref/str | `<3::detail_explain_30245>`、`<3::detail_explain_29335>`、`<3::detail_explain_29068>`<br>例：`    被攻击时， 有1%%的几率召唤出1只Lv35的狂暴之玩具士兵协助召唤者攻击敌人， 狂暴之玩具士兵存在60秒。 (召唤的怪物只能同时存在1只， 若召唤的怪物受到较大伤害， 则召唤时间结束前就会消失)\n(在决斗场中无效)` |
| `usable period` | 848 | 1,2 | int/str | 1 … 365（21 个不同值） |
| `custom animation` | 782 | 1 | str | `TitleAnimation/ghosthunter_blue.ani`、`TitleAnimation/ghosthunter_red.ani`、`TitleAnimation/chn_seahero.ani` |
| `required skill` | 489 | 1 | int | 33 … 91（3 个不同值） |
| `elemental property` | 467 | 1 | str | `[dark element]`、`[light element]`、`[fire element]` |
| `hide equipment` | 457 | 1,2,4 | str | `[hair avatar]`、`[pants avatar]`、`[waist avatar]` |
| `hide layer` | 457 | 5,7,4 | int/str | 100 … 2880（28 个不同值） |
| `routing priority` | 441 | 4,2,0 | str/int | 1 … 4（4 个不同值） |
| `hp regen speed` | 401 | 1 | int | -340 … 83（34 个不同值） |
| `spectrum` | 359 | 5 | int | 0 … 500（7 个不同值） |
| `all elemental resistance` | 320 | 1,3 | int/str | -12 … 15（15 个不同值） |
| `layer` | 318 | 1 | int | -1000 … 2150（28 个不同值） |
| `attack motion` | 318 | 3,2,4 | str | `[/attack`、``、`SandorExpellerGlow/Cast.ani` |
| `waiting motion` | 313 | 1 | str | `STLeftArmAnimation/Stay.ani`、`STLegAnimation/Stay.ani`、`STRightArmAnimation/Stay.ani` |
| `move motion` | 311 | 1 | str | `STLeftArmAnimation/Move.ani`、`STLegAnimation/Move.ani`、`STRightArmAnimation/Move.ani` |
| `damage motion 1` | 311 | 1,2 | str | `STLeftArmAnimation/Damage1.ani`、`STLegAnimation/Damage1.ani`、`STRightArmAnimation/Damage1.ani` |
| `damage motion 2` | 308 | 1,2 | str | `STLeftArmAnimation/Damage2.ani`、`STLegAnimation/Damage2.ani`、`STRightArmAnimation/Damage2.ani` |
| `sit motion` | 288 | 1 | str | `STLeftArmAnimation/Sit.ani`、`STLegAnimation/Sit.ani`、`STRightArmAnimation/Sit.ani` |
| `special monster drop` | 282 | 1,2 | int/str | 0 … 9（5 个不同值） |
| `difficulty for extra drop` | 282 | 1 | str | `[hero]` |
| `dungeon type for extra drop` | 282 | 1,6,7 | str | `[all]`、`[/dungeon`、`type` |
| `overturn motion` | 282 | 1,2,3 | str/int | 1 … 1（1 个不同值） |
| `down motion` | 279 | 1 | str | ``、`STLeftArmAnimation/Down.ani`、`STLegAnimation/Down.ani` |
| `pvp` | 263 | 0,1 | str | `[/pvp]KR`、`[/pvp`醌`、`[/pvp]婶` |
| `character item check` | 261 | 6,3,9 | str/int | 0 … 7（8 个不同值） |
| `piece set ability` | 203 | 1 | int | 3 … 3（1 个不同值） |
| `parameter basic explain` | 201 | 1,2 | ref/str | `<3::chn_parameter_basic_explain>`、`<3::chn_leshphon_3set_explain>`、`�`<br>例：`对类人族敌人的伤害 +10%%\n对不死族敌人的伤害 +10%%` |
| `impossible contents` | 195 | 4,6,7 | str | `disjoint`、`gift`、`upgrade` |
| `room list move speed rate` | 180 | 1,2,4 | float/str | 0.04 … 1（12 个不同值） |
| `etc motion` | 170 | 3,1,6 | str | `[/etc`、``、`motion�` |
| `special ability` | 160 | 1 | int | 1 … 1（1 个不同值） |
| `chat emoticon index` | 160 | 1,2,3 | int/str | 7 … 43（15 个不同值） |
| `dark resistance` | 141 | 1,3 | int/str | 2 … 20（13 个不同值） |
| `creature species` | 141 | 1 | int | 1 … 97（75 个不同值） |
| `mp max rate` | 137 | 1 | float | 5 … 15（4 个不同值） |
| `clear avatar` | 128 | 1 | int | 1 … 1（1 个不同值） |
| `extra icon` | 128 | 2 | str/int | 2 … 4（2 个不同值） |
| `fire resistance` | 117 | 1,3,4 | int/str | -10 … 20（17 个不同值） |
| `all activestatus resistance` | 114 | 1,3 | int/str | 3 … 50（12 个不同值） |
| `water resistance` | 90 | 1,3 | int/str | -5 … 20（12 个不同值） |
| `character name y revision` | 86 | 2,3,1 | int/str | 0 … 35（10 个不同值） |
| `light resistance` | 84 | 1,3 | int/str | -10 … 20（11 个不同值） |
| `output index` | 76 | 1 | int | 63000 … 2.74702e+06（76 个不同值） |
| `int data` | 69 | 10,12,22 | int/str | -1 … 654321（65 个不同值） |
| `item aura` | 67 | 4 | str/int | 4 … 1000（20 个不同值） |
| `light attack` | 65 | 1,2 | int/str | 3 … 40（13 个不同值） |
| `particle` | 65 | 5,6 | int/str | -10 … 100（4 个不同值） |
| `medal` | 63 | 1 | int | 350 … 2500（3 个不同值） |
| `water attack` | 60 | 1,2 | int/str | 1 … 40（13 个不同值） |
| `fullset basic explain` | 60 | 3,1,4 | str/ref | `[/set`、`<3::fullset_basic_explain_11250>`、`<3::fullset_basic_explain_10856>`<br>例：`被攻击时， 有2%%的几率召唤出1个信徒。` |
| `dark attack` | 58 | 1,2 | int/str | 3 … 40（12 个不同值） |
| `fire attack` | 58 | 1,2 | int/str | 3 … 40（12 个不同值） |
| `multiple then` | 57 | 0 |  | — |
| `epic routing` | 56 | 1 | int | 1 … 1（1 个不同值） |
| `creature minimum level` | 53 | 1 | int | 3 … 60（17 个不同值） |
| `freeze resistance` | 51 | 1 | int | -20 … 100（11 个不同值） |
| `poison resistance` | 50 | 1 | int | -9 … 40（7 个不同值） |
| `maximum level` | 48 | 1 | int | 59 … 59（1 个不同值） |
| `account bind linear ability` | 48 | 0 |  | — |
| `bleeding resistance` | 47 | 1,3 | int/str | 5 … 30（6 个不同值） |
| `cash` | 44 | 1 | int | 0 … 9900（6 个不同值） |
| `fullset explain` | 41 | 1 | ref/str | `    攻击或施放技能时， 有3%%的几率发动随机Buff。`、`<3::fullset_basic_explain_2684597>`、`<3::fullset_basic_explain_44835>`<br>例：`    攻击敌人或施放技能时， 有3%%的几率出现小魔女兔兔； 小魔女兔兔会随机发动Buff， 使召唤者和召唤者周围260px范围内的队员进入Buff状态。` |
| `confuse resistance` | 35 | 1 | int | -15 … 30（11 个不同值） |
| `emblem socket default` | 35 | 2 | str | `[D socket]`、`[A socket]`、`[B socket]` |
| `stun resistance` | 33 | 1,3 | int/str | 5 … 30（5 个不同值） |
| `creature physical attack` | 31 | 1,2 | int | 0 … 762（26 个不同值） |
| `effect` | 28 | 0 |  | — |
| `expand ani` | 27 | 4 | int | 0 … 9（3 个不同值） |
| `expand path` | 27 | 8,9,2 | str/int | 4 … 4（1 个不同值） |
| `creature magical attack` | 27 | 1 | int/str | 15 … 605（20 个不同值） |
| `curse resistance` | 26 | 1 | int | -20 … 15（8 个不同值） |
| `slow resistance` | 25 | 1,3 | int/str | 5 … 100（4 个不同值） |
| `string data` | 25 | 1,3,4 | str | `[/string`、`Common/Particle/halloween_ghost1.ptl`、`Common/Particle/Halloween_bat1.ptl` |
| `quest item drop rate bonus` | 24 | 1 | int | 7 … 7（1 个不同值） |
| `jump motion` | 23 | 1,2 | str | `pants_a/Jump.ani`、`cap_a/Jump.ani`、`coat_a/Jump.ani` |
| `separate physical attack` | 22 | 2 | int | 26 … 188（11 个不同值） |
| `separate magical attack` | 22 | 2 | int | 26 … 188（11 个不同值） |
| `fullset detail explain` | 20 | 3,4,1 | str/ref | `[/set`、`ability`、`<3::fullset_detail_explain_10856>`<br>例：`    被攻击时， 有2%%的几率召唤出1个Lv35的信徒协助召唤者攻击敌人， 信徒存在100秒。 (召唤的怪物只能同时存在1只， 若召唤的怪物受到较大伤害， 则召唤时间结束前就会消失)` |
| `lightning resistance` | 19 | 1 | int | 2 … 20（5 个不同值） |
| `blind resistance` | 18 | 1 | int | -20 … 20（5 个不同值） |
| `required full set for chatting emoticon` | 17 | 1 | int | 1 … 1（1 个不同值） |
| `custom wav` | 16 | 1,2 | str | `HALLOWEEN_GHOST`、`HALLOWEEN_BAT`、`SUPPER_01` |
| `jumpattack motion` | 16 | 1 | str | `pants_a/JumpAttack.ani`、`cap_a/JumpAttack.ani`、`coat_a/JumpAttack.ani` |
| `hide growtype avatar` | 16 | 3 | int | 2 … 4（3 个不同值） |
| `stone resistance` | 15 | 1 | int | 5 … 20（4 个不同值） |
| `rest motion` | 15 | 1 | str | `pants_a/Rest.ani`、`cap_a/Rest.ani`、`coat_a/Rest.ani` |
| `throw motion 1-1` | 15 | 1 | str | `pants_a/Throw1.ani`、`cap_a/Throw1.ani`、`coat_a/Throw1.ani` |
| `throw motion 1-2` | 15 | 1 | str | `pants_a/Throw2.ani`、`cap_a/Throw2.ani`、`coat_a/Throw2.ani` |
| `throw motion 2-1` | 15 | 1 | str | `pants_a/Command1.ani`、`cap_a/Summon1.ani`、`coat_a/Command1.ani` |
| `throw motion 2-2` | 15 | 1 | str | `pants_a/Command2.ani`、`cap_a/Summon2.ani`、`coat_a/Command2.ani` |
| `dash motion` | 15 | 1 | str | `pants_a/Dash.ani`、`cap_a/Dash.ani`、`coat_a/Dash.ani` |
| `dashattack motion` | 15 | 1 | str | `pants_a/DashAttack.ani`、`cap_a/DashAttack.ani`、`coat_a/DashAttack.ani` |
| `getitem motion` | 15 | 1 | str | `pants_a/GetItem.ani`、`cap_a/GetItem.ani`、`coat_a/GetItem.ani` |
| `buff motion` | 15 | 1 | str | `pants_a/Buff.ani`、`cap_a/Summon2.ani`、`coat_a/Buff.ani` |
| `sleep resistance` | 14 | 1 | int | 5 … 22（6 个不同值） |
| `burn resistance` | 13 | 1 | int | 5 … 20（3 个不同值） |
| `hold resistance` | 11 | 1 | int | 5 … 15（3 个不同值） |
| `push aside` | 11 | 1,2 | int/str | 2 … 50（4 个不同值） |
| `change status on change hp` | 10 | 20,15,21 | int/str | 2 … 50（3 个不同值） |
| `expiration date` | 10 | 1,2 | int/str | 777 … 1.24637e+09（4 个不同值） |
| `throw motion 3-1` | 10 | 1 | str | `pants_a/MomentaryThrow1.ani`、`coat_a/MomentaryThrow1.ani`、`axea/Deliver1.ani` |
| `throw motion 3-2` | 10 | 1 | str | `pants_a/MomentaryThrow2.ani`、`coat_a/MomentaryThrow2.ani`、`axea/Deliver2.ani` |
| `creature physical critical hit` | 10 | 1 | float | 1 … 5（2 个不同值） |
| `active status control info` | 9 | 5,6 | int/str | 0 … 40（12 个不同值） |
| `name tag img` | 9 | 4 | int/str | 0 … 18（19 个不同值） |
| `name tag offset` | 9 | 3 | int | -23 … 16（11 个不同值） |
| `name tag bar height rate` | 9 | 1 | float | 1 … 1（1 个不同值） |
| `name tag bar alpha` | 9 | 1,2 | int/str | 150 … 180（2 个不同值） |
| `name tag bar offset` | 9 | 7,3 | int/str | -10 … 9（9 个不同值） |
| `creature magical critical hit` | 9 | 1 | float | 1 … 5（2 个不同值） |
| `rigidity` | 8 | 1 | int | 30 … 100（4 个不同值） |
| `creature skill charge time rate` | 7 | 1 | float/str | -10 … -5（3 个不同值） |
| `target` | 6 | 1,2 | str/int | -1 … 500（2 个不同值） |
| `piercing resistance` | 6 | 1,3 | int/str | 10 … 25（3 个不同值） |
| `creature skill consume mp rate` | 5 | 1 | float | -12 … -8（3 个不同值） |
| `duration` | 4 | 1 | int | 5000 … 60000（4 个不同值） |
| `probability` | 4 | 1,2 | int/str | 3 … 50（3 个不同值） |
| `user power war point` | 3 | 1 | int | 3 … 3000（2 个不同值） |
| `mp regen speed rate` | 3 | 1 | int | 25 … 30（2 个不同值） |
| `throw motion 4-1` | 3 | 1 | str | `axea/Blast1.ani`、`rosarya/Blast1.ani`、`scythea/Blast1.ani` |
| `throw motion 4-2` | 3 | 1 | str | `axea/Blast2.ani`、`rosarya/Blast2.ani`、`scythea/Blast2.ani` |
| `creature skill over charge time rate` | 3 | 1 | float | -10 … -10（1 个不同值） |
| `creature experience amount rate` | 3 | 1 | float | 10 … 10（1 个不同值） |
| `creature stuck` | 3 | 1 | float | -3 … -3（1 个不同值） |
| `hardcoding cooltime` | 2 | 1 | int | 1000 … 5000（2 个不同值） |
| `passive object` | 2 | 7 | int/str | 0 … 48045（6 个不同值） |
| `reduce duration at pvp module` | 1 | 1 | int | 75 … 75（1 个不同值） |
| `summon monster` | 1 | 4 | int/str | -1 … 50077（3 个不同值） |
| `active status` | 1 | 4 | str/int | 0 … 61（2 个不同值） |
| `stat` | 1 | 3 | str/int | 50 … 50（1 个不同值） |
| `lift up` | 1 | 1 | str | `3簻�` |
| `deelement resistance` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `deadlystrike resistance` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `avatar func filter+` | 1 | 0 |  | — |
| `y move dash speed` | 1 | 1 | float | 0.5 … 0.5（1 个不同值） |

## 可堆叠物品 `.stk`（7,495 个文件，95 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `name` | 7,495 | 1 | ref/str | `远古精灵的秘药`、`옵왯옵있쟉분`、`Buff赠礼`<br>例：`光之沃德咯斯` |
| `usable job` | 7,494 | 1 | str | `[all]`、`[fighter]`、`[gunner]` |
| `icon` | 7,494 | 2 | str/int | 0 … 734（712 个不同值） |
| `stackable type` | 7,494 | 2,3 | str/int | 0 … 24（22 个不同值） |
| `grade` | 7,491 | 1 | int | 0 … 70（54 个不同值） |
| `attach type` | 7,444 | 1 | str | `[trade]`、`[free]`、`[trade delete]` |
| `name2` | 7,406 | 1,4,2 | ref/str | `2012 New Year Package`、`Legacy of Weapon`、`2011 Championship Avatar`<br>例：`Manaade` |
| `rarity` | 7,363 | 1 | int | 0 … 4（5 个不同值） |
| `move wav` | 7,255 | 1,2,3 | str/int | 0 … 48（11 个不同值） |
| `minimum level` | 7,118 | 1 | int | 0 … 70（58 个不同值） |
| `field image` | 4,718 | 2 | str/int | 0 … 82（83 个不同值） |
| `weight` | 4,151 | 1 | int/float | 0 … 500（13 个不同值） |
| `explain` | 3,443 | 1,5,4 | ref/str | `전이공간에서만 나오는 마법의 힘을 담은 돌. 크건 작건 항상 큐브 형태를 지니고 있다`、`무기구를 뽑아 봅시다.`、`    使用后， 在30分钟内通关任意地下城， 可获得1.5倍的经验值； 该效果不会因角色在地下`<br>例：`    使用后， 可以恢复MP最大值的30%%， 且无需冷却时间。` |
| `price` | 3,194 | 1,2,3 | int/str | 0 … 4e+06（140 个不同值） |
| `int data` | 2,821 | 17,15,19 | int/str | -20 … 1e+08（7,685 个不同值） |
| `flavor text` | 2,367 | 1 | str/ref | `<三倍袖珍罐活动>`、`<3倍袖珍罐活动>`、`<2012쾨뉴쌘쟉관>`<br>例：`    你不要和我抢萨乌塔的角……它是我的……` |
| `stack limit` | 2,251 | 1,2 | int/str | 1 … 1e+09（14 个不同值） |
| `string data` | 2,251 | 1,3,4 | str/int | 4 … 20（3 个不同值） |
| `cool time` | 1,578 | 1,3,2 | int/str | 1 … 8.64e+07（30 个不同值） |
| `npc gift disallowance` | 1,347 | 2,1,3 | int/str | 0 … 9（7 个不同值） |
| `icon mark` | 1,303 | 2 | str/int | 5 … 44（30 个不同值） |
| `package data` | 1,005 | 28,20,18 | int | 0 … 2.74309e+06（4,997 个不同值） |
| `avatar package preview info` | 883 | 2,3,5 | str/int | 0 … 31（32 个不同值） |
| `suitable job` | 765 | 1 | str | `[thief]`、`[swordman]`、`[fighter]` |
| `enchant` | 698 | 0 |  | — |
| `booster info` | 679 | 0,3,2 | str | `[/booster`、`info]`、`"` |
| `value` | 627 | 1,2 | int/str | 0 … 400000（16 个不同值） |
| `cooltime group` | 621 | 1,2,4 | int/str | 0 … 200（23 个不同值） |
| `item group name` | 578 | 1 | str | `potion`、`stuff etc`、`animal stuff` |
| `package data selection` | 556 | 4,12 | int | 1 … 2.68151e+06（95 个不同值） |
| `avatar emblem target type` | 545 | 1,2,4 | str | `[C socket]`、`[A socket]`、`[S socket]` |
| `creation rate` | 491 | 1 | int | 0 … 2000（8 个不同值） |
| `need material` | 486 | 2,3,1 | int/str | 1 … 2.74924e+06（87 个不同值） |
| `sub type` | 484 | 1 | int | 0 … 2（3 个不同值） |
| `stat change duration` | 322 | 2,3,5 | str/int | 6 … 7.2e+06（18 个不同值） |
| `expert type` | 243 | 1 | str | `[enchanter]`、`[doll_controller]`、`[alchemist]` |
| `bead item` | 223 | 2,0 | int | 3 … 2.61004e+06（5 个不同值） |
| `stat change` | 209 | 6,3,12 | str/int | -45 … 4000（25 个不同值） |
| `hp recovery` | 183 | 4,5,6 | str/int | 1 … 30000（52 个不同值） |
| `mp recovery` | 171 | 4,5,6 | str/int | -1100 … 30000（47 个不同值） |
| `usable period` | 166 | 1,2 | int/str | 1 … 60（8 个不同值） |
| `monster card id` | 151 | 1 | int | 3600 … 2.68227e+06（151 个不同值） |
| `effect maintenance` | 124 | 4 | int | 0 … 1（2 个不同值） |
| `cooltime maintenance` | 112 | 3 | int | 1 … 1（1 个不同值） |
| `appendage group` | 99 | 1 | int | 0 … 5（6 个不同值） |
| `summon apc` | 90 | 5,6,9 | int/str | -1 … 900000（74 个不同值） |
| `special monster drop` | 88 | 2,1 | int/str | 1 … 8（4 个不同值） |
| `difficulty for extra drop` | 88 | 1 | str | `[hero]` |
| `dungeon type for extra drop` | 88 | 1 | str | `[all]` |
| `exp bonus rate` | 80 | 1,2,3 | float/str | 0.2 … 2（6 个不同值） |
| `monster summons` | 68 | 5,6 | int/str | -1 … 900000（84 个不同值） |
| `active status recovery` | 54 | 4,3 | str/int | -1 … 75（9 个不同值） |
| `package data include usable period` | 49 | 21,18,39 | int | 0 … 2.74702e+06（221 个不同值） |
| `disable icon` | 32 | 2 | str/int | 1 … 15（8 个不同值） |
| `advance altar need gage` | 32 | 1 | int | 5 … 75（7 个不同值） |
| `use 2nd upgrade table` | 27 | 1,0 | str | `�`、`�`、`쉥` |
| `use wav` | 22 | 1,2 | str/int | 1 … 4（2 个不同值） |
| `my status` | 22 | 5,6,4 | int/str | 1 … 20000（18 个不同值） |
| `use broadcast` | 19 | 1 | int | 0 … 1（2 个不同值） |
| `equipment reinforcement ticket` | 16 | 2,1 | int/str | 1 … 12（12 个不同值） |
| `finish point price` | 12 | 1 | int | 1 … 50（5 个不同值） |
| `appendage stackable buff index` | 11 | 1,2 | str/int | 0 … 10（6 个不同值） |
| `enchant random` | 10 | 0 |  | — |
| `consume item` | 9 | 2,4 | int | 1 … 3037（7 个不同值） |
| `except status recovery` | 9 | 4,3 | str/int | 20 … 75（3 个不同值） |
| `shared effect` | 9 | 2,1 | int/str | 1 … 1（1 个不同值） |
| `avatar` | 8 | 6 | int | 0 … 1.61005e+06（13 个不同值） |
| `avatar gift type` | 7 | 1 | int | 1 … 9（7 个不同值） |
| `randombox` | 6 | 0 |  | — |
| `medal` | 5 | 1 | int | 10 … 20（2 个不同值） |
| `buff` | 5 | 3,4 | str/int | 10000 … 600000（4 个不同值） |
| `creature` | 4 | 16 | int | 1 … 63047（7 个不同值） |
| `etc` | 4 | 4,37 | int | 1 … 10000（14 个不同值） |
| `guild power war point` | 3 | 1 | int | 500 … 3000（3 个不同值） |
| `type` | 3 | 1 | int | 0 … 2（3 个不同值） |
| `3choro enchant` | 3 | 0 |  | — |
| `creature minimum level` | 3 | 1 | int | 1 … 1（1 个不同值） |
| `use effect explain` | 3 | 2,1 | int/str | 0 … 0（1 个不同值） |
| `emancipate ticket` | 2 | 1 | int | 0 … 1（2 个不同值） |
| `cash` | 2 | 1 | int | 80 … 250（2 个不同值） |
| `cera` | 2 | 37,10 | int | 1 … 6000（26 个不同值） |
| `random` | 2 | 0 |  | — |
| `bp recovery` | 2 | 4 | str/int | 50 … 1000（3 个不同值） |
| `summon npc` | 2 | 1,2 | int/str | 1000 … 1000（1 个不同值） |
| `daily rebirth box` | 2 | 0 |  | — |
| `event monster summons` | 2 | 6 | int | -1 … 300000（5 个不同值） |
| `upgrade limit cube info` | 2 | 0 |  | — |
| `use item emoticon index` | 2 | 2 | int/str | 40 … 41（2 个不同值） |
| `linking quest index` | 1 | 1 | int | 3826 … 3826（1 个不同值） |
| `randombox_goblin` | 1 | 0 |  | — |
| `randombox_samsung` | 1 | 0 |  | — |
| `do not delete` | 1 | 0 |  | — |
| `stackable` | 1 | 4 | int | 1 … 7570（4 个不同值） |
| `hp max` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `mp max` | 1 | 1 | int | 27 … 27（1 个不同值） |

## 技能 `.skl`（1,349 个文件，57 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `name` | 1,349 | 1 | ref | `<12::activepropertystuckup_ex_name>`、`<12::alchemy_name>`、`<12::name_14830>`<br>例：`千手奥义` |
| `name2` | 1,349 | 1,2 | ref/str/int | 6 … 6（1 个不同值）<br>例：`Hands and eyes` |
| `type` | 1,349 | 1 | str | `[passive]`、`[active]` |
| `skill class` | 1,349 | 1 | int | 0 … 4（5 个不同值） |
| `maximum level` | 1,349 | 1 | int | 1 … 100（9 个不同值） |
| `growtype maximum level` | 1,349 | 6 | int | 0 … 100（11 个不同值） |
| `skill fitness growtype` | 1,349 | 1,5,6 | int | 0 … 5（6 个不同值） |
| `icon` | 1,349 | 4,5,6 | str/int | 0 … 365（366 个不同值） |
| `basic explain` | 1,348 | 1,2,3 | ref/str/int | 1 … 1（1 个不同值）<br>例：`    增加投掷类技能的填装数和射出的速度， 并且减少投掷的时间间隔。` |
| `explain` | 1,346 | 1 | ref | `<12::activepropertystuckup_ex_explain>`、`<12::alchemy_explain>`、`<12::explain_14835>`<br>例：`    增加投掷类技能的填装数和射出的速度， 并且减少投掷的时间间隔。` |
| `required level` | 1,336 | 1 | int | 0 … 70（30 个不同值） |
| `purchase cost` | 1,030 | 1,2,20 | int | 0 … 100（14 个不同值） |
| `required level range` | 994 | 1 | int | 1 … 10（6 个不同值） |
| `level property` | 994 | 12,8,18 | int/float/ref | -6 … 99（68 个不同值）<br>例：`填充数增加率 : <int>\n发射速度增加 : <int>%%\n投掷时间间隔减少率 : <int>%%` |
| `pre required skill` | 946 | 2,0,4 | int | 1 … 169（104 个不同值） |
| `pvp` | 940 | 0,1,12 | str/int | -1 … 7（4 个不同值） |
| `static data` | 671 | 0,1,2 | int/str | -5000 … 2e+06（168 个不同值） |
| `command` | 631 | 3,4,5 | str | `(RIGHT),`、`(SKILL)`、`(DOWN),` |
| `command key explain` | 603 | 1,2 | ref/str | `<12::command_key_explain_18370>`、`<12::command_key_explain_18680>`、`<12::command_key_explain_18630>`<br>例：`操作指令 : →←↑→ + Z` |
| `durability decrease rate` | 585 | 1 | int | 0 … 400（22 个不同值） |
| `death tower` | 526 | 0 |  | — |
| `skill preloading image` | 523 | 3,0,5 | str | `[/skill`、`preloading`、`image�` |
| `dungeon` | 503 | 0 |  | — |
| `warroom` | 500 | 0 |  | — |
| `level info` | 499 | 6,21,301 | int | -469 … 300000（5,939 个不同值） |
| `skill command advantage` | 347 | 2,35,3 | int/str | 10 … 50（4 个不同值） |
| `consume mp` | 343 | 2 | int | 0 … 9000（114 个不同值） |
| `special purchase cost` | 319 | 1 | int | 0 … 3（4 个不同值） |
| `feature skill type` | 318 | 1 | int | 1 … 1（1 个不同值） |
| `cool time` | 308 | 2,3 | int/str | 0 … 200000（43 个不同值） |
| `weapon effect type` | 297 | 1,2 | str | `[physical]`、`[magical]`、`�` |
| `consume item` | 237 | 3,0 | int | 0 … 3037（10 个不同值） |
| `shake screen` | 194 | 2 | int | 1 … 10000（26 个不同值） |
| `casting time` | 187 | 2 | int | 0 … 2000（15 个不同值） |
| `feature skill index` | 182 | 1,2,30 | int/str/float | 1 … 165（39 个不同值） |
| `explain ex` | 174 | 1 | ref | `<12::basic_attack_up_ex_explain2>`、`<12::FlameBullet_ex_plain2>`、`<12::FreezeBullet_ex_explain2>`<br>例：`    提升基本技能的熟练度。\n每增加Lv1该技能时， 攻击力增加量 : 10%%` |
| `basic explain ex` | 174 | 1,3,2 | ref/str | `<12::basic_attack_up_ex_basic_explain2>`、`<12::flameBullet_ex_basic_explain2>`、`<12::freeze_bullet_basic_explain2>`<br>例：`    提升基础精通的效果。` |
| `skill under cooltime effect` | 78 | 0,1 | int | 8 … 69（2 个不同值） |
| `auto cooltime apply` | 78 | 1 | int | 0 … 1（2 个不同值） |
| `special level up` | 71 | 8,12,4 | int/str | -40 … 1000（26 个不同值） |
| `command customizing` | 68 | 1,2 | int/str | 0 … 0（1 个不同值） |
| `second growtype maximum level` | 59 | 12 | int | 0 … 30（4 个不同值） |
| `skill fitness second growtype` | 59 | 1,6 | int | 0 … 5（6 个不同值） |
| `skill under cooltime effect each` | 54 | 0 |  | — |
| `league ban` | 25 | 1 | int | 1 … 1（1 个不同值） |
| `steel learning skill` | 25 | 4 | int | 1 … 200（4 个不同值） |
| `assault` | 16 | 0 |  | — |
| `purchase gsp` | 16 | 1 | int | 1 … 1（1 个不同值） |
| `purchase gold` | 16 | 1 | int | 100000 … 100000（1 个不同值） |
| `linked blast add point` | 15 | 1 | int | 1 … 2（2 个不同值） |
| `seal enable` | 13 | 1,2 | int/str | 1 … 1（1 个不同值） |
| `is linked blast` | 8 | 1 | int | 1 … 1（1 个不同值） |
| `limit count` | 6 | 50,1,30 | int | 1 … 22（21 个不同值） |
| `auto limit count reduce` | 5 | 1 | int | 0 … 0（1 个不同值） |
| `maintain mp` | 4 | 2 | float | 1 … 60（4 个不同值） |
| `active seal enable` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `linked blast dec point` | 1 | 1 | int | 1 … 1（1 个不同值） |

## 任务 `.qst`（3,316 个文件，52 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `grade` | 3,316 | 1,2 | str | `[epic]`、`[common unique]`、`[achievement]` |
| `npc index` | 3,316 | 1 | int | 1 … 1000（48 个不同值） |
| `type` | 3,316 | 1 | str | `[seeking]`、`[condition under clear]`、`[meet npc]` |
| `level` | 3,315 | 2 | int | 0 … 99（69 个不同值） |
| `complete npc index` | 3,314 | 1 | int | -1 … 97（45 个不同值） |
| `int data` | 3,313 | 2,1,3 | int | -1 … 2.74921e+06（1,157 个不同值） |
| `name` | 3,313 | 1 | ref/str | `<11::name_25540>`、`<11::name_24520>`、`<11::2nd_chro_name_2>`<br>例：`幽灵列车的传说` |
| `depend message` | 3,313 | 1 | ref | `<11::Basictraning_Verrict_depend>`、`<11::NewConTest_depend>`、`<11::training_depend_Verrickt>`<br>例：`冒险家， 你听过幽灵列车的传说吗？\n听说那是一辆正在疾驰中的列车， 突然遭到了恶灵的入侵。 列车上的人都被恶灵吸去了灵魂， 变成了没有知觉的人偶……虽然是传说， 但也够吓人的。\n对了， 你说这个传说会不会是真的啊？ 听说有人真的见过幽灵列车啊！\n唉~如果那个传说是真的， 那么列车上那些真实的生命， 现在肯定都变成了充满恶灵气息的躯壳了吧~` |
| `condition message` | 3,313 | 1 | ref | `<11::event_end>`、`<11::condition_message_9950>`、`<11::condition_message_12195>`<br>例：`    前往海上列车的『列车上的海贼』和『夺回西部线』， 收集[幽灵宝珠]， 要求地下城难度为英雄级。` |
| `solve message` | 3,313 | 2,1,3 | ref/str/int | 0 … 57（10 个不同值）<br>例：`这、 这是……幽灵宝珠！！ 难道， 幽灵列车的传闻是真的？ 我的天啊！！！` |
| `reward type` | 3,302 | 1,2,3 | str/int | 7 … 7（1 个不同值） |
| `reward int data` | 3,295 | 2,4,0 | int | 0 … 2.74921e+06（788 个不同值） |
| `sub type` | 3,287 | 1,5 | int | -1 … 4229（21 个不同值） |
| `reward selection int data` | 3,230 | 0,10,6 | int | 1 … 2.74905e+06（1,157 个不同值） |
| `grow type` | 3,141 | 1 | int | -1 … 4（5 个不同值） |
| `job` | 3,136 | 1 | str | `[all]`、`[swordman]`、`[mage]` |
| `difficulty` | 2,519 | 1 | str | `D`、`W`、`C` |
| `pre required quest` | 2,332 | 1,0,2 | int/float | 1 … 20574（1,743 个不同值） |
| `gold multiple` | 2,193 | 1,2 | int/str | 1 … 1800（20 个不同值） |
| `exposed by npc` | 970 | 1 | int | 0 … 1（2 个不同值） |
| `ignore quest level 4 exp` | 942 | 1 | int | 1 … 1（1 个不同值） |
| `relation quest` | 515 | 1 | int | 134 … 20557（510 个不同值） |
| `collision quest` | 461 | 3,0,4 | int | 9 … 7625（307 个不同值） |
| `monster reward item` | 378 | 0,7,21 | int | -1 … 63006（588 个不同值） |
| `job change quest` | 349 | 1 | int | 0 … 20（5 个不同值） |
| `dungeon info` | 324 | 2,4,12 | int | -1 … 11007（66 个不同值） |
| `event` | 295 | 1 | int | 1 … 1（1 个不同值） |
| `effect after clear quest` | 244 | 1 | int | 0 … 1（2 个不同值） |
| `collision reward int data` | 196 | 5,7,11 | int/str | -1 … 39398（204 个不同值） |
| `depend give item` | 187 | 0,2,4 | int | 1 … 7184（66 个不同值） |
| `target character` | 182 | 6,21,3 | int/str | -1 … 4（5 个不同值） |
| `enemy reward item` | 141 | 408,24,8 | int | -1 … 61804（290 个不同值） |
| `delete npc index` | 133 | 1 | int | -1 … 57（7 个不同值） |
| `appear map` | 132 | 4 | int | -1 … 6220（18 个不同值） |
| `clear reward item` | 120 | 0,36,6 | int | -1 … 4105（24 个不同值） |
| `dialog` | 77 | 8,9,10 | int/ref/str | 0 … 61236（81 个不同值）<br>例：`<monster::61491>我……感觉到……你身上有一股……很强大的……精神力……\n相信你……你的肉……肯定……非常……好！` |
| `cant giveup` | 62 | 1 | int | 1 … 2（2 个不同值） |
| `first exposed by npc` | 57 | 1 | int | 0 … 1（2 个不同值） |
| `substitutive names` | 56 | 1,0 | ref | `<11::3rd_chronicle_10_sub>`、`<11::sub_fullclear>`、`<11::North_Gent05_sub>`<br>例：`在醉客中寻找没有支付账款的大叔。` |
| `grow number` | 29 | 1 | int | 0 … 3（4 个不同值） |
| `mail time` | 15 | 1 | int | 0 … 1（2 个不同值） |
| `mail title` | 15 | 1 | ref | `<11::change_mail_title_1>`、`<11::change_mail_title_2>`、`<11::change_mail_title_3>`<br>例：`阿甘左留言` |
| `mail contents` | 15 | 1,2 | ref/str | `<11::change_mail_1>`、`<11::change_mail_2>`、`<11::change_mail_3>`<br>例：`我就直说重点了。 ‘以后世上将会出现流着肮脏血液的生物， 并带来死亡！’虽然不知道这句话的意思， 但这也是让我无法忘记的一句话。 若有缘分， 将来我们还会再见面的。 祝你好运。  --阿甘左` |
| `mail enclose` | 13 | 2,4 | int/str | 0 … 2.68081e+06（6 个不同值） |
| `creature kind` | 12 | 1 | int | 1 … 23（9 个不同值） |
| `creature level` | 12 | 1 | int | 10 … 36（8 个不同值） |
| `belong to winning power` | 10 | 1 | int | 0 … 1（2 个不同值） |
| `searching information` | 9 | 1 | int | 0 … 0（1 个不同值） |
| `first int data` | 8 | 2 | int | 1 … 3256（5 个不同值） |
| `first condition message` | 8 | 1 | ref | `<11::condition_message_18191>`、`<11::condition_message_18251>`、`<11::condition_message_18231>`<br>例：`((后续确认` |
| `schedule` | 3 | 24,12 | str/int | 0 … 0（1 个不同值） |
| `pvp rank` | 2 | 1 | int | 0 … 11（2 个不同值） |

## 怪物 `.mob`（1,354 个文件，177 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `name` | 1,354 | 1,2,3 | ref/str/int | 1 … 7（5 个不同值）<br>例：`黑鳞莫贝尼` |
| `ability category` | 1,354 | 15,27,9 | str/int | 0 … 5e+07（256 个不同值） |
| `level` | 1,354 | 2 | int | 1 … 99（74 个不同值） |
| `weight` | 1,353 | 2,31 | int/str | 0 … 8e+07（66 个不同值） |
| `category` | 1,352 | 3,1,4 | str | `[melee combat]`、`[close-carefully]`、`[human]` |
| `move speed` | 1,352 | 2 | int | 0 … 3500（58 个不同值） |
| `attack speed` | 1,352 | 2 | int | 0 … 4000（47 个不同值） |
| `hit recovery` | 1,352 | 2 | int | -500 … 9.6e+06（62 个不同值） |
| `face image` | 1,344 | 2,3 | str/int | 0 … 553（528 个不同值） |
| `attack info` | 1,332 | 2,1,3 | str | ``、`AttackInfo/Attack.atk`、`AttackInfo/Attack1.atk` |
| `stuckbonus on damage` | 1,119 | 4 | int | 0 … 35（11 个不同值） |
| `die effect` | 1,102 | 3 | int | -1 … 29（31 个不同值） |
| `warlike` | 1,062 | 1 | int | -50 … 1500（27 个不同值） |
| `cast speed` | 1,052 | 2 | int | 0 … 4000（50 个不同值） |
| `common champion drop item` | 929 | 2,0 | int | 3171 … 9000（3 个不同值） |
| `item` | 811 | 0,2,6 | int/str | 30 … 10000（133 个不同值） |
| `floating height` | 786 | 1 | int | 0 … 180（23 个不同值） |
| `cooltime` | 776 | 2,1,3 | int | 0 … 1e+11（98 个不同值） |
| `ability table` | 770 | 1 | int | 0 … 3（4 个不同值） |
| `ai pattern` | 761 | 0,2,4 | str | `[/ai`、`ai/Event.ai`、`ai/MoveMethod.ai` |
| `think term` | 754 | 1 | int | 10 … 3000（16 个不同值） |
| `destination change term` | 752 | 1,2,3 | int/str | 7 … 1e+09（17 个不同值） |
| `lie frame` | 705 | 5 | int | 0 … 7（8 个不同值） |
| `waiting action` | 701 | 1 | str | `Action/Stay.act`、`action/Stay.act`、`Action/stay.act` |
| `keep distance with target` | 695 | 1,2,6 | int/str | 0 … 1000（33 个不同值） |
| `vision` | 694 | 1,2 | int/str | 10 … 10000（31 个不同值） |
| `move action` | 674 | 1,2 | str | `Action/Move.act`、`Action/move.act`、`action/Move.act` |
| `sight` | 660 | 1 | int | -1 … 10000（26 个不同值） |
| `water resistance` | 657 | 2 | int | -60 … 1000（24 个不同值） |
| `width` | 653 | 2 | int | 0 … 150（28 个不同值） |
| `waiting motion` | 649 | 1 | str | `Animation/Stay.ani`、`Animation_Goblin/Stay.ani`、`ITAnimation/Stay.ani` |
| `damage motion 1` | 644 | 1 | str | `Animation/Damage1.ani`、`Animation_Goblin/Damage1.ani`、`Animation_MadDog/Damage1.ani` |
| `attack delay` | 637 | 1 | int | 300 … 7000（25 个不同值） |
| `damage action 1` | 632 | 1 | str | `Action/Damage1.act`、`action/Damage1.act`、`Action/damage1.act` |
| `damage motion 2` | 625 | 1 | str | `Animation/Damage2.ani`、`Animation_Goblin/Damage2.ani`、`Animation_MadDog/Damage2.ani` |
| `damage sound` | 623 | 1 | str | `R_GOBLIN_DMG`、`DRAGONMAN_DMG`、`R_THROWER_DMG` |
| `move motion` | 620 | 1 | str | `Animation/move.ani`、`Animation/Move.ani`、`Animation_Goblin/Move.ani` |
| `damage action 2` | 615 | 1,2 | str | `Action/Damage2.act`、`action/Damage2.act`、`Action/damage2.act` |
| `dark resistance` | 611 | 2 | int | -60 … 1000（20 个不同值） |
| `die sound` | 600 | 1,2 | str | `R_GOBLIN_DIE`、`DRAGONMAN_DIE`、`R_THROWER_DIE` |
| `fire resistance` | 599 | 2 | int | -100 … 9999（26 个不同值） |
| `freeze resistance` | 585 | 2,0 | int | -20 … 10000（16 个不同值） |
| `attack kind` | 579 | 24,36,12 | int/float | 0 … 1000（59 个不同值） |
| `attack motion` | 579 | 2,1,3 | str | ``、`PeterThePiperAnimation/PlayPipe.ani`、`PeterThePiperAnimation/PlayPipe_SuperArmor.ani` |
| `curse resistance` | 568 | 2,0 | int | -10 … 10000（13 个不同值） |
| `attack action` | 565 | 2,1,4 | str | `Action/Attack.act`、`Action/Attack2.act`、`Action/Attack1.act` |
| `light resistance` | 563 | 2,6 | int/str | -60 … 1000（24 个不同值） |
| `overturn motion` | 550 | 1,2 | str | `Animation/Overturn.ani`、`Animation_Goblin/Overturn.ani`、`Animation_MadDog/Overturn.ani` |
| `down motion` | 540 | 1 | str | `Animation/Down.ani`、`Animation_Goblin/Down.ani`、`Animation_MadDog/Down.ani` |
| `sit motion` | 531 | 1 | str | `Animation/Sit.ani`、`Animation_Goblin/Sit.ani`、`Animation_MadDog/Sit.ani` |
| `stone resistance` | 515 | 2,0 | int | -10 … 10000（15 个不同值） |
| `blind resistance` | 507 | 2,0 | int | -10 … 10000（15 个不同值） |
| `sit action` | 506 | 1 | str | `Action/Sit.act`、`action/Sit.act`、`Action/sit.act` |
| `hp regen speed` | 505 | 2 | int | 0 … 40000（22 个不同值） |
| `etc motion` | 504 | 2,3,4 | str | ``、`CommonAni/DefenseBarrier.ani`、`CommonAni/CastBG.ani` |
| `stun resistance` | 503 | 2,0 | int | -10 … 10000（15 个不同值） |
| `overturn action` | 502 | 1,2 | str | `Action/Overturn.act`、`Action/overturn.act`、`action/Overturn.act` |
| `int data` | 500 | 1,2,3 | int/str | -4000 … 1.57e+06（190 个不同值） |
| `down action` | 497 | 1,2 | str | `Action/Down.act`、`Action/down.act`、`action/Down.act` |
| `hold resistance` | 492 | 2,0 | int | -10 … 10000（14 个不同值） |
| `sleep resistance` | 490 | 2,0 | int | -10 … 10000（13 个不同值） |
| `confuse resistance` | 489 | 2,0 | int | -100 … 10000（14 个不同值） |
| `poison resistance` | 486 | 2,0 | int | -30 … 10000（16 个不同值） |
| `slow resistance` | 485 | 2,3 | int/str | -200 … 10000（16 个不同值） |
| `speech on situation` | 456 | 0,6,12 | str/ref/int | 0 … 3（4 个不同值）<br>例：`战士的命运在这里结束！` |
| `lightning resistance` | 441 | 2,0 | int | -30 … 10000（18 个不同值） |
| `bleeding resistance` | 434 | 2,0 | int | -30 … 10000（15 个不同值） |
| `mp regen speed` | 397 | 2 | int | 0 … 100（4 个不同值） |
| `burn resistance` | 394 | 2 | int | -100 … 10000（17 个不同值） |
| `independent drop` | 394 | 14,28,70 | int/str | 0 … 9e+06（883 个不同值） |
| `appear sound` | 327 | 1 | str | ``、`THROWER_MEET_02`、`FT_AVATAR_HORROR_02` |
| `common champion elemental property` | 325 | 5,1,4 | str | `[dark element]`、`[water element]`、`[no element]` |
| `targeting nearest` | 325 | 1 | int | 1 … 1（1 个不同值） |
| `intelligence` | 291 | 3,4,8 | int/str | 5 … 10000（18 个不同值） |
| `ambient sound` | 254 | 1 | str | `THROWER_AMB_02`、``、`DOLL_FLOAT_LOOP` |
| `normal` | 234 | 4,2 | str/int | -50 … 4000（5 个不同值） |
| `master` | 234 | 4,2 | str/int | 0 … 2000（3 个不同值） |
| `king` | 234 | 4,2 | str/int | 0 … 2000（2 个不同值） |
| `keep range distance with target` | 226 | 4,5,6 | int/str | -20 … 2000（42 个不同值） |
| `hero` | 225 | 4,5,6 | str/int | 0 … 0（1 个不同值） |
| `attack sound` | 217 | 1 | str | ``、`R_GOBLIN_TALK`、`THROWER_ATK` |
| `action list` | 194 | 3,2,1 | str | `Action/Attack.act`、`Action/Attack1.act`、`Action/Attack2.act` |
| `expert` | 192 | 4 | str | `ai/Event.ai`、`ai/MoveMethod.ai`、`ai/Action.ai` |
| `last action` | 167 | 1,2,3 | str | `Action/Die.act`、`Action/die.act`、`Action/Destroy.act` |
| `proc action` | 149 | 1,2 | str | `Action/Proc.act`、`Action/proc.act`、`action/Proc.act` |
| `piercing resistance` | 148 | 2,0 | int | -10 … 150（11 个不同值） |
| `etc attack info` | 143 | 1,2,3 | str | `AttackInfo/Bite.atk`、`AttackInfo/Rolling.atk`、`AttackInfo/ThrowDown.atk` |
| `targeting bonus` | 141 | 26,27,25 | int/str | -1 … 110（21 个不同值） |
| `targeting time term` | 141 | 1 | int | -1 … 1300（6 个不同值） |
| `level of difficulty` | 129 | 0 |  | — |
| `set damage check` | 101 | 1 | int | 1500 … 5000（6 个不同值） |
| `targeting low hp` | 101 | 1 | int | 1 … 1（1 个不同值） |
| `targeting high level` | 98 | 1 | int | 1 … 2（2 个不同值） |
| `jump power` | 93 | 2 | int | 100 … 900（8 个不同值） |
| `atk super on scr` | 91 | 6,0,24 | int/str | -1 … 45000（21 个不同值） |
| `targeting low level` | 90 | 1 | int | 1 … 1（1 个不同值） |
| `weapon break resistance` | 87 | 2 | int | 0 … 200（7 个不同值） |
| `spawn prob` | 83 | 1 | int | 5 … 40（7 个不同值） |
| `hp regen rate` | 80 | 2 | float | 0 … 0（1 个不同值） |
| `jump speed` | 77 | 2 | int | 50 … 200（7 个不同值） |
| `stuck resistance` | 69 | 2,0 | int | 0 … 150（9 个不同值） |
| `etc action` | 68 | 1,3,2 | str | `Action/bubble.act`、`Action/Landing.act`、`Action/AirShot.act` |
| `add gravity in aerial` | 67 | 3 | float/int | -300 … 20（4 个不同值） |
| `fix direction` | 65 | 2,1,3 | int/str | 1 … 1（1 个不同值） |
| `overhead gauge type` | 58 | 1 | int | 1 … 1（1 个不同值） |
| `event super on scr` | 55 | 9,8,10 | int/str | -1 … 100000（23 个不同值） |
| `jump motion` | 53 | 1 | str | ``、`AlexAni/JumpAttack.ani`、`SpiderBossAni/Jump.ani` |
| `base table` | 47 | 2,1 | str | `NewMonsters/AdvanceAtlar/table/AdvanceAltarMonst`、``NewMonsters/AdvanceAtlar/table/AdvanceAltarMons`、`�` |
| `equipment` | 46 | 2,3,6 | str/int | 1 … 5（4 个不同值） |
| `throw attack` | 44 | 24,32,26 | str/int | -110 … 50590（51 个不同值） |
| `ex` | 42 | 2 | int | -30 … 2000（4 个不同值） |
| `change direction by target` | 41 | 1 | int | 0 … 1（2 个不同值） |
| `armor break resistance` | 40 | 2 | int | 50 … 100（4 个不同值） |
| `is direction to move` | 40 | 1,3,2 | int/str | 0 … 2（3 个不同值） |
| `death tower item` | 38 | 0,2,4 | int | 2000 … 10000（8 个不同值） |
| `ready action` | 32 | 6,8,12 | str/int | -100 … 300（11 个不同值） |
| `come in action` | 29 | 3,4 | int/str | 120 … 1500（12 个不同值） |
| `superarmor on attack` | 29 | 2 | int | 0 … 50（3 个不同值） |
| `summon skill status up rate` | 25 | 10 | float | 0 … 10（11 个不同值） |
| `monster title` | 24 | 1 | str | `../title_ani/pirate_vicecaptain.ani`、`../title_ani/pirate_unit_mermaid.ani`、`../title_ani/pirate_botti.ani` |
| `initial target` | 24 | 0 |  | — |
| `super champion drop item` | 22 | 0,2 | int | 3166 … 4000（2 个不同值） |
| `hold attack` | 22 | 15,13,17 | int/str | -500 … 80（10 个不同值） |
| `summon skill status up type` | 20 | 1 | int | 1 … 1（1 个不同值） |
| `attack down prob` | 20 | 2,3,4 | int | 0 … 100（2 个不同值） |
| `jumpattack motion` | 18 | 1 | str | `Animation_Skeleton/JumpAttack.ani`、`Animation_CuladSkeleton/JumpAttack.ani`、`Animation_HydeSkeleton/JumpAttack.ani` |
| `jumpattack info` | 17 | 1 | str | `AttackInfo/JumpAttack.atk`、`../Skeleton/AttackInfo/JumpAttack.atk` |
| `moveback action` | 16 | 1,2 | str | `Action/back.act`、`Action/Move_Back.act`、`Action/Move_b.act` |
| `targeting attacker` | 15 | 1 | int | 1 … 1（1 个不同值） |
| `counter attack` | 14 | 9,7,10 | str/int | 0 … 100（10 个不同值） |
| `ridableobject skill` | 13 | 25,26,27 | int/str | -1 … 12（11 个不同值） |
| `ridableskill explain` | 12 | 0 |  | — |
| `dash attack` | 11 | 18,20 | int/str | 0 … 30000（19 个不同值） |
| `damage time balance` | 11 | 4 | int | 2 … 30（8 个不同值） |
| `stun time balance` | 11 | 4,5 | int/str | 2 … 30（8 个不同值） |
| `out of targetting` | 10 | 1 | int | 1 … 1（1 个不同值） |
| `jump attack` | 10 | 22,24 | str/int/float | 0 … 800（10 个不同值） |
| `targeting low physical defense` | 10 | 1 | int | 1 … 1（1 个不同值） |
| `targeting downed` | 9 | 1 | int | 1 … 1（1 个不同值） |
| `list` | 8 | 4,2,6 | int | 1 … 2.74914e+06（116 个不同值） |
| `hell monster` | 8 | 1 | int | 1 … 1（1 个不同值） |
| `keep distance` | 8 | 1 | int | 30 … 80（3 个不同值） |
| `pvp` | 8 | 10 | float | 0 … 2.3（2 个不同值） |
| `jump action` | 7 | 1 | str | `Action/jump.act`、`Action/_jump.act` |
| `targeting high hp` | 7 | 1 | int | 1 … 1（1 个不同值） |
| `drop item offset` | 7 | 2 | int | 0 … 300（4 个不同值） |
| `dash action` | 7 | 1 | str | `Action/dash.act`、`action/teleport2.act`、`action/run.act` |
| `non targeted` | 6 | 1 | int | 1 … 1（1 个不同值） |
| `back vision` | 6 | 1 | int | -1 … 0（2 个不同值） |
| `no change target` | 6 | 1 | int | 0 … 0（1 个不同值） |
| `physical attack besed on diff` | 6 | 420,426,6 | float/int/str | 0.4 … 1139.65（143 个不同值） |
| `is grabable` | 5 | 1 | int | 0 … 1（2 个不同值） |
| `reflection object` | 5 | 20,28,10 | int | 0 … 100（15 个不同值） |
| `destroy count` | 5 | 1 | int | 1 … 10（3 个不同值） |
| `destroy count damage` | 5 | 1 | int | 1 … 1（1 个不同值） |
| `dashattack action` | 5 | 1 | str | `Action/DashAttack.act`、`Action/Attack1.act`、`action/run1.act` |
| `diving sight` | 5 | 2 | int | 80 … 100（2 个不同值） |
| `pattern` | 4 | 4,3 | int | 0 … 5（4 个不同值） |
| `targeting from direction` | 4 | 1 | int | 1 … 1（1 个不同值） |
| `warp attack` | 4 | 14 | str/int | 0 … 10000（6 个不同值） |
| `come in action ex` | 3 | 4 | str/int | 150 … 400（4 个不同值） |
| `is on the object` | 3 | 2 | int | 1 … 20（2 个不同值） |
| `come in motion` | 2 | 3 | int/str | 150 … 300（2 个不同值） |
| `basic action` | 2 | 1 | str | `Action/Stay.act`、`Action/Basic.act` |
| `flying mark` | 2 | 1 | int | 0 … 0（1 个不同值） |
| `hp max` | 1 | 2 | int | 1000 … 3000（2 个不同值） |
| `mp max` | 1 | 6 | int/str | 0 … 3000（3 个不同值） |
| `specific gen rate item` | 1 | 0 |  | — |
| `target appendage` | 1 | 1 | str | `DARK SCALP` |
| `pattern cooltime` | 1 | 3 | int/str | 10000 … 50000（2 个不同值） |
| `jumpattack action` | 1 | 1 | str | `Action/jumpAttack.act` |
| `normal dash speed` | 1 | 2 | int | 150 … 450（2 个不同值） |
| `slant dash speed` | 1 | 2 | int | 228 … 476（2 个不同值） |
| `consume mp` | 1 | 98 | int | 0 … 30（5 个不同值） |
| `explain` | 1 | 1 | ref | `<7::explain_59012>`<br>例：`看来我还要继续修炼……` |
| `strong` | 1 | 2 | int | 30 … 20000（2 个不同值） |
| `weak` | 1 | 2 | int | 30 … 6000（2 个不同值） |

## 地图 `.map`（2,337 个文件，65 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `player number` | 2,337 | 2 | int | 2 … 8（3 个不同值） |
| `pvp start area` | 2,337 | 12 | int | 0 … 2832（387 个不同值） |
| `type` | 2,337 | 1,3 | str | `[normal]`、`[boss]`、`[dummy]` |
| `tile` | 2,337 | 7,6,5 | str | `Tile/ForestOver.til`、`Tile/hm01.til`、`Tile/SkyCastleNPoll.til` |
| `map name` | 2,334 | 2,1,3 | ref/str/int | 0 … 62（12 个不同值）<br>例：`PVP无名` |
| `pathgate pos` | 2,273 | 8 | int | -200 … 9469（1,450 个不同值） |
| `sound` | 2,269 | 2,1,3 | str | `WIND_AMB_03`、`WIND_AMB_01`、`G_AMON` |
| `monster` | 2,157 | 80,70,60 | int/str | -18 … 64632（2,776 个不同值） |
| `greed` | 2,145 | 1,4,6 | str | `BB BB`、`FF FF`、`EE EE` |
| `passive object` | 2,088 | 24,12,32 | int/str | -980 … 48094（2,521 个不同值） |
| `animation` | 2,087 | 30,20,60 | int/str | -378 … 10724（2,088 个不同值） |
| `dungeon` | 2,059 | 1,0 | int | 1 … 20024（120 个不同值） |
| `background animation` | 1,925 | 6,9,3 | str | `[below]`、`[distantback]`、`[middleback]` |
| `far sight scroll` | 1,902 | 1 | int | 0 … 70（5 个不同值） |
| `near sight scroll` | 1,898 | 1 | int | 100 … 120（3 个不同值） |
| `monster specific ai` | 1,849 | 8,6,7 | str/int | 0 … 3543（45 个不同值） |
| `middle sight scroll` | 1,738 | 1 | int | 60 … 90（3 个不同值） |
| `event monster position` | 1,526 | 12,9,15 | int/str | -106 … 2458（1,244 个不同值） |
| `special passive object` | 1,217 | 11,44,22 | int/str | -1 … 62015（1,667 个不同值） |
| `extended tile` | 538 | 4,5,6 | str | `Tile/hmtileex.til`、`Tile/rc01_1.til`、`Tile/NightFieldTileEx.til` |
| `npc` | 465 | 5,10,15 | int/str | -84 … 3294（262 个不同值） |
| `dungeon start area` | 357 | 4 | int | -142 … 3600（466 个不同值） |
| `pvp practice start area` | 139 | 8 | int | 17 … 2360（154 个不同值） |
| `ai character` | 131 | 8,16,32 | int/str | 0 … 29999（323 个不同值） |
| `monster team` | 64 | 2,1,6 | int | 0 … 100（2 个不同值） |
| `town movable area` | 64 | 12,6,24 | int | -5 … 3777（243 个不同值） |
| `virtual movable area` | 64 | 8,16,4 | int | 2 … 3774（322 个不同值） |
| `center index` | 56 | 1 | int | 64597 … 64597（1 个不同值） |
| `summon start area` | 56 | 4 | int | 1 … 190（3 个不同值） |
| `time line` | 53 | 0 |  | — |
| `heroes mode map index` | 52 | 1 | int | 6516 … 17018（51 个不同值） |
| `camera edge exception` | 51 | 1 | int | 1 … 1（1 个不同值） |
| `camera edge recovery object` | 51 | 6,2,7 | str/int | 1 … 12690（3 个不同值） |
| `absolute start path` | 44 | 1 | str | `[right]`、`[left]` |
| `background effect` | 44 | 29 | int/str | 1 … 2800（7 个不同值） |
| `block path` | 44 | 4,5 | str/int | 5 … 5（1 个不同值） |
| `block effect` | 44 | 6 | str/int | 12550 … 12553（2 个不同值） |
| `tile option` | 44 | 3,1,4 | str | `[upper]`、`[/tile`、`option�` |
| `monster condition` | 29 | 40,10 | int/str | 0 … 50097（53 个不同值） |
| `map loading image path` | 23 | 1 | str | `Sprite\Interface\TowersStoryImage\Throwman.img`、`Sprite\Interface\TowersStoryImage\Bone.img`、`Sprite\Interface\TowersStoryImage\HunterHunter.i` |
| `monster spawn pos` | 22 | 13,10,7 | int | 2 … 2169（205 个不同值） |
| `show dust` | 21 | 2 | str | `Common/CommonEffect/Animation/SandDust.ani`、`Common/CommonEffect/Animation/FootPrintOnSand.an` |
| `apc random point` | 17 | 1 | int | 100 … 900（11 个不同值） |
| `guild agit entrance info` | 11 | 10,6,11 | int/str/float | -2 … inf（11 个不同值） |
| `champion` | 9 | 1 | int | 1 … 2（2 个不同值） |
| `blood monster` | 9 | 660,420,540 | int | 0 … 62011（268 个不同值） |
| `blood phase time` | 9 | 396,252,366 | int/float/str | 0 … 6000（89 个不同值） |
| `iga animation` | 6 | 5 | int/str | 0 … 1404（12 个不同值） |
| `attacked monster info` | 5 | 280,245,140 | int | 0 … 20024（132 个不同值） |
| `shadow type` | 4 | 1 | str | `[mirror]` |
| `defense monster` | 3 | 110 | int | 0 … 200000（23 个不同值） |
| `defense phase time` | 3 | 66 | int/float | 0 … 2000（14 个不同值） |
| `chaos phase time` | 3 | 1 | int | 30 … 100（2 个不同值） |
| `chaos phase max` | 3 | 1 | int | 4 … 10（2 个不同值） |
| `chaos gate index` | 2 | 1 | int | 3010 … 3011（2 个不同值） |
| `chaos final gate index` | 2 | 1,2 | int/str | 3010 … 3011（2 个不同值） |
| `opening bgm` | 1 | 2 | str/int | 17500 … 17500（1 个不同值） |
| `chaos phase fp` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `auto revive interval` | 1 | 1 | int | 60 … 60（1 个不同值） |
| `chaos gate bonus fp` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `chaos zone` | 1 | 0 |  | — |
| `sort bottom` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `item` | 1 | 0 |  | — |
| `ultimate monster` | 1 | 200 | int | 0 … 62134（31 个不同值） |
| `ultimate phase time` | 1 | 140 | int/float/str | 0 … 5000（25 个不同值） |

## 地下城 `.dgn`（139 个文件，123 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `cutscene image` | 139 | 2 | str/int | 0 … 0（1 个不同值） |
| `minimum required level` | 139 | 1,0 | int | 1 … 70（58 个不同值） |
| `basis level` | 139 | 1,0 | int | 1 … 71（59 个不同值） |
| `pathgate object` | 137 | 10,0 | int | 361 … 12571（372 个不同值） |
| `greed` | 137 | 1,3,4 | str | `AA`、`BB`、`BBFFFFFFFFEE` |
| `minimap image` | 136 | 1 | str | `Map/MiniMap/Act1.img`、`Map/MiniMap/Act3.img`、`Map/MiniMap/Act2.img` |
| `maze info` | 136 | 0 |  | — |
| `size` | 136 | 2 | int | 1 … 11（11 个不同值） |
| `start map` | 136 | 2,4,0 | int | 0 … 25075（9 个不同值） |
| `name` | 136 | 1 | ref/str | `<2::name_villageattack_5>`、`<2::name_villageattack_2>`、`<2::name_villageattack_1>`<br>例：`<2::name_>` |
| `explain` | 136 | 1,2,3 | ref/str/int | 4 … 4（1 个不同值）<br>例：`<2::explain_>` |
| `champion` | 135 | 5 | int | 0 … 38（27 个不同值） |
| `entering title` | 132 | 1 | str | ``、`Title/Lorien.ani`、`Title/KingsRuins.ani` |
| `boss map` | 121 | 2,4,6 | int | -1 … 10（12 个不同值） |
| `experience increasing point` | 116 | 1 | float/int | 0.1 … 8（35 个不同值） |
| `worldmap pattern info` | 94 | 4 | int/str | 0 … 11（12 个不同值） |
| `special passive object item` | 81 | 10,0,22 | int/str | -1 … 2.74923e+06（112 个不同值） |
| `map specification` | 80 | 3,4,5 | int | 0 … 61001（95 个不同值） |
| `seal door map index` | 57 | 1 | int | 60001 … 60055（52 个不同值） |
| `seal door pos` | 57 | 2 | int | 0 … 8（8 个不同值） |
| `hit count` | 57 | 5 | int | 50 … 50（1 个不同值） |
| `seal door appear rate` | 57 | 1 | int | 1 … 10（3 个不同值） |
| `hell dungeon` | 56 | 1,2 | int/str | 1 … 1（1 个不同值） |
| `event monster` | 56 | 7 | int | 1 … 61728（20 个不同值） |
| `event monster3` | 48 | 7,9 | int/str | 1 … 64701（16 个不同值） |
| `worldmap info` | 45 | 5,3 | int/str | 8 … 369（33 个不同值） |
| `quest connection` | 23 | 3 | int | -1 … 7731（29 个不同值） |
| `boss map specification` | 22 | 3,4,9 | int | 0 … 17058（40 个不同值） |
| `escape hell` | 21 | 1 | int | 1 … 1（1 个不同值） |
| `coin limit` | 21 | 1 | int | 3 … 8（2 个不同值） |
| `dungeon type` | 19 | 1 | str | `advance altar`、`tower of death`、`power dungeon` |
| `required item` | 18 | 3 | int | 1 … 2.74924e+06（13 个不同值） |
| `advance altar type` | 15 | 1 | str | `normal`、`survival` |
| `advance altar map` | 15 | 9,6,0 | int/str | 0 … 25116（47 个不同值） |
| `advance altar clear reward` | 15 | 0 |  | — |
| `advance altar survival map` | 15 | 0,99 | int | 25117 … 25131（15 个不同值） |
| `schedule` | 11 | 6,24,25 | str/int | 0 … 69（2 个不同值） |
| `prohibit practice` | 10 | 1,2 | int/str | 1 … 1（1 个不同值） |
| `ancient dungeon` | 9 | 1,2 | int/str | 1 … 1（1 个不同值） |
| `recommended level` | 9 | 2,5 | int/str | 1 … 70（11 个不同值） |
| `monster type spawn prob` | 8 | 20,1 | int | 0 … 70（5 个不同值） |
| `monster type spawn cost` | 8 | 4,1 | int | 0 … 50（5 个不同值） |
| `player kc` | 8 | 1,4 | str/int | 0 … 30（2 个不同值） |
| `kill count const` | 8 | 1 | float/int | 0 … 0.00033（2 个不同值） |
| `join cost gold` | 8 | 1 | int | 0 … 40000（4 个不同值） |
| `gold drop prob` | 8 | 1 | int | 0 … 0（1 个不同值） |
| `common monster item drop prob` | 8 | 1 | int | 0 … 0（1 个不同值） |
| `common champion item drop prob` | 8 | 1 | int | 0 … 0（1 个不同值） |
| `super champion item drop prob` | 8 | 1 | int | 0 … 0（1 个不同值） |
| `boss item drop prob` | 8 | 1 | int | 0 … 0（1 个不同值） |
| `common monster exp const` | 8 | 1,2 | int/str | 0 … 861（6 个不同值） |
| `common champion exp const` | 8 | 1 | int | 0 … 1724（6 个不同值） |
| `super champion exp const` | 8 | 1 | int | 0 … 2585（6 个不同值） |
| `boss exp const` | 8 | 1 | int | 0 … 3447（6 个不同值） |
| `battle spawn time` | 8 | 1,2 | int/str | 0 … 180000（2 个不同值） |
| `herosmode enable` | 7 | 1 | int | 1 … 1（1 个不同值） |
| `herosmode required quest` | 7 | 1 | int | 5823 … 5888（7 个不同值） |
| `monsterapc diff table` | 7 | 1,2 | str | `Dungeon/Impossible/table/MonsterApcDifficultyBon`、`铕�`、`�` |
| `revision table` | 7 | 1,2 | str | `Dungeon/WarRoom/table/TowerOfBloodyFight.tbl`、`Dungeon/SouthernDale/table/SouthernDale.tbl`、`Dungeon/Towers/table/TowerOfBloodyFight.tbl` |
| `dimension dungeon` | 6 | 2 | int | 1 … 6（6 个不同值） |
| `necessary party` | 6 | 1 | int | 3 … 3（1 个不同值） |
| `evil` | 6 | 5 | int | 50 … 950（10 个不同值） |
| `evil high level` | 6 | 5 | int | 250 … 950（9 个不同值） |
| `evil rate` | 6 | 4 | int | 30 … 120（3 个不同值） |
| `monster difficulty bonus` | 6 | 65 | int/float | 1 … 15（9 个不同值） |
| `event required item` | 5 | 3 | int | 1 … 2.74924e+06（4 个不同值） |
| `event dungeon` | 5 | 1 | int | 1 … 1（1 个不同值） |
| `event dungeon difficulty` | 5 | 1 | int | 0 … 1（2 个不同值） |
| `event dungeon cof` | 5 | 1 | int | 0 … 0（1 个不同值） |
| `clear reward item` | 5 | 2 | int | 1 … 2.74924e+06（4 个不同值） |
| `warroom map index` | 5 | 1 | int | 45000 … 45004（5 个不同值） |
| `spawn common monster index` | 5 | 4,5,6 | int | 40001 … 40024（24 个不同值） |
| `spawn common champion index` | 5 | 5,4 | int | 41001 … 41023（23 个不同值） |
| `spawn super champion index` | 5 | 4,3,5 | int | 42001 … 42020（19 个不同值） |
| `spawn boss index` | 5 | 3,4 | int | 43001 … 43016（16 个不同值） |
| `spawn step max` | 5 | 1 | int | 5 … 5（1 个不同值） |
| `spawn step resource pool` | 5 | 5 | int | 200 … 700（5 个不同值） |
| `monster type spawn interval rate` | 5 | 4 | float | 1 … 2.5（4 个不同值） |
| `monster spawn base interval` | 5 | 1 | int | 2000 … 2000（1 个不同值） |
| `monster spawn random interval` | 5 | 1 | int | 2000 … 2000（1 个不同值） |
| `max monster` | 5 | 1 | int | 30 … 30（1 个不同值） |
| `common monster item drop list` | 5 | 0 |  | — |
| `common champion item drop list` | 5 | 0 |  | — |
| `super champion item drop list` | 5 | 0 |  | — |
| `boss item drop list` | 5 | 0 |  | — |
| `monster exp bonus per user decrease` | 5 | 1 | float | 0.2 … 0.2（1 个不同值） |
| `result exp bonus per user decrease` | 5 | 1 | float | 0.2 … 0.2（1 个不同值） |
| `fatigue` | 5 | 1 | int | 0 … 0（1 个不同值） |
| `fatigue result` | 5 | 1 | int | 0 … 0（1 个不同值） |
| `advance altar survival clear reward` | 4 | 0 |  | — |
| `clear condition` | 3 | 0 |  | — |
| `ai character appear rate` | 3 | 1 | int | 100 … 100（1 个不同值） |
| `tower max clear item num` | 3 | 1 | int | 5 … 10（2 个不同值） |
| `tower high skill initial cool time` | 3 | 2 | int | 0 … 1（2 个不同值） |
| `tower high skill initial cool time rate` | 3 | 2 | float | 0 … 1（2 个不同值） |
| `tower fp cubepiece` | 3 | 1 | int | 0 … 1（2 个不同值） |
| `tower limit of stackable item` | 3 | 1,2 | int/str | 0 … 1（2 个不同值） |
| `point by type` | 3 | 3 | int | 10 … 100（3 个不同值） |
| `boss room entrance condition` | 2 | 14,5 | int/str | 1 … 50097（7 个不同值） |
| `gold card use` | 2 | 1 | int | 0 … 0（1 个不同值） |
| `limit party count` | 2 | 1 | int | 1 … 2（2 个不同值） |
| `blood max round` | 2 | 1 | int | 7 … 15（2 个不同值） |
| `blood dungeon` | 2 | 1 | int | 1 … 2（2 个不同值） |
| `death tower map indexes` | 2 | 91,51 | int | 1 … 31025（115 个不同值） |
| `tower dialog` | 2 | 3 | int/ref/str | 1 … 1（1 个不同值）<br>例：` <apc::-1>我是死神， 渴望和强者对决的人啊， 欢迎你来到死亡国度……` |
| `tower recovery` | 2 | 3 | int | 0 … 100（6 个不同值） |
| `tower equalization` | 2 | 1386 | float | 0.5 … 210.7（431 个不同值） |
| `tower apc equalization` | 2 | 1386 | float | 0.5 … 390.71（437 个不同值） |
| `tower monster equalization` | 2 | 1386 | float | 0.5 … 98（392 个不同值） |
| `village attack revenge dungeon` | 1 | 4 | int | 0 … 3（4 个不同值） |
| `dummy appear count` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `named monster map pos` | 1 | 18 | int | 0 … 4（4 个不同值） |
| `realdungeon checkup` | 1 | 7 | int/str | 3 … 59015（4 个不同值） |
| `ridable` | 1 | 22 | int | 0 … 61235（12 个不同值） |
| `event dungeon reward type` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `event dungeon block item use` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `event dungeon block skill use` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `rhythm success score` | 1 | 6 | int | 1 … 3（3 个不同值） |
| `powerwar dungeon` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `tower random map indexes` | 1 | 1 | int | 8 … 8（1 个不同值） |
| `tower stage` | 1 | 3 | int | 1 … 25044（3 个不同值） |
| `tower item drop` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `limit inout count` | 1 | 1 | int | 3 … 3（1 个不同值） |

## 配置 `.etc` / `.lst`（165 个文件，687 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `level` | 28 | 1,4,3 | int | 0 … 37635（241 个不同值） |
| `item` | 22 | 146,156,4 | int/str | 0 … 2.68217e+06（404 个不同值） |
| `skill` | 20 | 238,0,6 | int/str | 1 … 190（120 个不同值） |
| `grow type` | 18 | 1 | int | 1 … 2（2 个不同值） |
| `awakening type` | 18 | 1 | int | 0 … 1（2 个不同值） |
| `job name` | 17 | 1 | str | `웨펀마스터`、`소울브링어` |
| `grade` | 9 | 1,5 | int | 1 … 5（4 个不同值） |
| `character type` | 8 | 1 | str | `[at fighter]`、`[at gunner]`、`[fighter]` |
| `rare rate` | 8 | 16 | str/int | 900 … 900（1 个不同值） |
| `upper grade` | 8 | 1 | int | 2 … 2（1 个不同值） |
| `upper rare rate` | 8 | 16 | str/int | 250 … 325（4 个不同值） |
| `hat avatar` | 8 | 71,15,47 | int | 3 … 2.74175e+06（245 个不同值） |
| `hair avatar` | 8 | 71,15,47 | int | 3 … 2.74185e+06（245 个不同值） |
| `face avatar` | 8 | 65,15,47 | int | 3 … 2.74195e+06（230 个不同值） |
| `neck avatar` | 8 | 71,15,47 | int | 3 … 2.74205e+06（245 个不同值） |
| `coat avatar` | 8 | 71,15,47 | int | 3 … 2.74216e+06（245 个不同值） |
| `pants avatar` | 8 | 71,15,47 | int | 3 … 2.74226e+06（245 个不同值） |
| `belt avatar` | 8 | 71,67,15 | int | 3 … 2.74236e+06（241 个不同值） |
| `shoes avatar` | 8 | 71,15,47 | int | 3 … 2.74246e+06（245 个不同值） |
| `material` | 8 | 3 | int | 1 … 21（2 个不同值） |
| `material_upper` | 8 | 3 | int | 1 … 899（2 个不同值） |
| `world drop` | 7 | 696,498,16731 | int/str | -1 … 2.68038e+06（253 个不同值） |
| `drop prob count` | 5 | 1 | int | 4 … 7（2 个不同值） |
| `drop prob` | 5 | 49,78,28 | int/str | 0 … 9000（46 个不同值） |
| `dungeon difficulty drop bonusrate` | 5 | 25,5 | float/int | 0 … 1200（12 个不同值） |
| `basis of rarity dicision` | 5 | 24,6,19 | int | 0 … 1e+06（25 个不同值） |
| `item drop ref table` | 5 | 297,296 | int/str | 0 … 99（100 个不同值） |
| `notice` | 4 | 1,2 | int | 0 … 61000（3 个不同值） |
| `type` | 4 | 12,1 | int/float | 0 … 2（5 个不同值） |
| `coin` | 4 | 36,24,1 | int/str | 0 … 117412（22 个不同值） |
| `table` | 3 | 4335 | int/float | 0 … 2.68164e+06（3,099 个不同值） |
| `cost weights by rarity` | 3 | 6 | int/float | 0.25 … 8（10 个不同值） |
| `stat weights by rarity` | 3 | 6 | float/int | 0.4 … 1.4（6 个不同值） |
| `cost` | 3 | 100 | int | 0 … 87600（100 个不同值） |
| `repair cost rate by upgrade level` | 3 | 100 | float | 1 … 1（1 个不同值） |
| `destroy level by rarity` | 3 | 4 | str/int | 8 … 8（1 个不同值） |
| `max upgrade level by rarity` | 3 | 4 | str/int | 50 … 50（1 个不同值） |
| `disjoint` | 3 | 0 |  | — |
| `reward item prob` | 3 | 3 | int | 47 … 100（4 个不同值） |
| `reward gold weight` | 3 | 1 | float | 7 … 11（2 个不同值） |
| `reward exp weight` | 3 | 16,99,8 | float/int | 0 … 13.9406（116 个不同值） |
| `dungeon` | 3 | 4,48,596 | int/str/ref | -1 … 1.75e+07（117 个不同值）<br>例：`艾尔文防线` |
| `reward_server` | 3 | 0 |  | — |
| `message` | 3 | 9,63,0 | str/int | 2 … 52（24 个不同值） |
| `title` | 3 | 1 | ref/str | `活动展示界面`、`<4::tutorialBook_title_1>`、`<4::tutorialtip_title_1>`<br>例：`角色的操作方法 (移动)` |
| `reward` | 3 | 4,616,8 | int | 0 … 2.74923e+06（46 个不同值） |
| `physical attack` | 3 | 1 | int | 10 … 50（3 个不同值） |
| `magical attack` | 3 | 1 | int | 10 … 50（3 个不同值） |
| `hp max` | 3 | 1 | int | 55 … 500（3 个不同值） |
| `mp max` | 3 | 1 | int/str | 110 … 500（2 个不同值） |
| `move speed` | 3 | 1 | int | 6 … 50（3 个不同值） |
| `attack speed` | 3 | 1 | int | 6 … 50（3 个不同值） |
| `cast speed` | 3 | 1 | int | 8 … 50（3 个不同值） |
| `party member drop bonusrate` | 3 | 20,4 | float | 1 … 2（6 个不同值） |
| `monster type drop bonusrate` | 3 | 20 | float | 1 … 4（4 个不同值） |
| `npc info` | 3 | 17,14,8 | str/int | 12 … 12（1 个不同值） |
| `avatar` | 3 | 159954,156066,16182 | int | -15 … 2.74318e+06（59,213 个不同值） |
| `end` | 3 | 0,1 | str | `�` |
| `active status max level` | 2 | 1 | int | 150 … 150（1 个不同值） |
| `active status duration` | 2 | 17,18 | int | 0 … 20（5 个不同值） |
| `active status power 1` | 2 | 34,36 | float/int | -0.5 … 1500（16 个不同值） |
| `active status power 2` | 2 | 34,36 | float | 0 … 7200（7 个不同值） |
| `active status user to user damage rate` | 2 | 1 | float | 0.5 … 0.5（1 个不同值） |
| `dead tower active status user to user damage rate` | 2 | 1 | float | 0.5 … 0.5（1 个不同值） |
| `rarity weight` | 2 | 12,6 | str/float/int | 1 … 8（8 个不同值） |
| `bgm` | 2 | 6,3 | str/int | 0 … 21（3 个不同值） |
| `channel` | 2 | 5,1 | int/str | 1 … 10（4 个不同值） |
| `onoff` | 2 | 1,2 | int/str | 0 … 1（2 个不同值） |
| `action point list` | 2 | 1985 | int/str | 0 … 124（125 个不同值） |
| `action point user message` | 2 | 18 | int/str | 10 … 90（9 个不同值） |
| `action point system message` | 2 | 2 | int/str | 100 … 100（1 个不同值） |
| `action point medal reward` | 2 | 12 | int | 1 … 2.68077e+06（11 个不同值） |
| `action point today reward` | 2 | 25 | int/str | 1 … 2.68078e+06（13 个不同值） |
| `quest_helper` | 2 | 8,7 | int | 30 … 2.68192e+06（8 个不同值） |
| `recovery_hp_mp` | 2 | 2,1 | int | 1 … 364（2 个不同值） |
| `free_stamina` | 2 | 2 | int/str | 10 … 364（2 个不同值） |
| `setup` | 2 | 4,48 | int | -8 … 300（26 个不同值） |
| `event` | 2 | 91,56 | int/str | 0 … 255（11 个不同值） |
| `physical defense` | 2 | 1 | int | 17 … 50（2 个不同值） |
| `magical defense` | 2 | 1 | int | 17 … 50（2 个不同值） |
| `reward card num` | 2 | 99,8 | int | 1 … 54（53 个不同值） |
| `apc exp weight` | 2 | 1 | int | 3 … 3（1 个不同值） |
| `monster exp weight` | 2 | 1 | str | `S`、`黥` |
| `nation code` | 2 | 1 | int | 1 … 3（2 个不同值） |
| `script version` | 2 | 1 | int | 2.00804e+07 … 2.01102e+07（2 个不同值） |
| `stuck` | 2 | 1 | float | -1.1 … -0.6（2 个不同值） |
| `stuck resistance` | 2 | 1 | int | 6 … 11（2 个不同值） |
| `hit recovery` | 2 | 1 | int | 27 … 55（2 个不同值） |
| `magical critical hit` | 2 | 1 | float | 1.1 … 2.2（2 个不同值） |
| `physical critical hit` | 2 | 1 | float | 1.1 … 2.2（2 个不同值） |
| `inventory limit` | 2 | 1 | int | 50 … 2100（2 个不同值） |
| `premium` | 2 | 117,180 | int/str | 0 … 2.68194e+06（87 个不同值） |
| `creature` | 2 | 54,153 | int/str | 0 … 117515（55 个不同值） |
| `package` | 2 | 44,170 | int/str | -1 … 2.68228e+06（57 个不同值） |
| `bonus item info` | 2 | 54,48 | int | 1 … 2.74924e+06（54 个不同值） |
| `gift disallowance` | 2 | 140,401 | int | 100017 … 500022（469 个不同值） |
| `not stackable buy` | 2 | 2,9 | int | 100075 … 117467（11 个不同值） |
| `recommended avatar list` | 2 | 7200,3790 | int | 0 … 2.74318e+06（7,211 个不同值） |
| `category event tag` | 2 | 4 | int | 0 … 1（2 个不同值） |
| `random buff info` | 2 | 48,104 | int/float | -20 … 100（36 个不同值） |
| `tip` | 2 | 12,23 | ref | `<4::pvp_tip1>`、`<4::pvp_tip2>`、`<4::pvp_tip3>`<br>例：`为了更流利地施放连续技， 请先掌握[上挑]、 [上勾拳]、 [膝撞]等浮空技能。` |
| `slang` | 2 | 1,0 | str | `[/SLANG�` |
| `image` | 2 | 9,1 | int/str | -1 … 61000（9 个不同值） |
| `job const` | 2 | 1 | int | 1 … 7（2 个不同值） |
| `required level` | 1 | 1 | int | 60 … 60（1 个不同值） |
| `required item` | 1 | 4 | str/int | 3299 … 3299（1 个不同值） |
| `upgrade info` | 1 | 20 | int | -1 … 2e+08（14 个不同值） |
| `ui` | 1 | 1 | str | `UI/ActionPointSystem/APSystem_main.ui` |
| `properties` | 1 | 1 | str | `Etc/APSystem_Properties.etc` |
| `active status etc parameters` | 1 | 144 | float | 0 … 10500（16 个不同值） |
| `active status level rate for prob` | 1 | 1 | int | 500 … 500（1 个不同值） |
| `active status level rate for power` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `active status level absolute rate` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `lightning time per number` | 1 | 1 | int | 500 … 500（1 个不同值） |
| `option mapping table` | 1 | 10 | str/int | 0 … 4（5 个不同值） |
| `option data` | 1 | 15 | int/str | 0 … 8000（5 个不同值） |
| `amplification weight by level` | 1 | 1 | float | 0.01 … 0.01（1 个不同值） |
| `equip level const` | 1 | 1 | int | 55 … 55（1 个不同值） |
| `purify material` | 1 | 2 | int | 1 … 1183（2 个不同值） |
| `invest option` | 1 | 12 | int/str | 1 … 1187（5 个不同值） |
| `reinvest option` | 1 | 12 | int/str | 1 … 1191（5 个不同值） |
| `bonus weight by equipment type` | 1 | 12 | int | 0 … 1（2 个不同值） |
| `amplification const` | 1 | 1022 | int/str | 0 … 21391（64 个不同值） |
| `point info` | 1 | 2 | str | `当前的活跃值为`、`点。` |
| `todays mission` | 1 | 40 | int/str | 2 … 217（9 个不同值） |
| `message by point` | 1 | 18 | int/str | 0 … 100（12 个不同值） |
| `todays prize` | 1 | 6 | str | `쏟휑쉽쟨`、`活跃值 : `、`듐` |
| `notice message` | 1 | 5 | str | `注意事项`、`1. 活跃度奖牌将在隔天登录时发放。`、`2. 奖牌以邮件形式发放， 不可交易。` |
| `insert rarity` | 1 | 3 | str | `rare`、`relic`、`unique` |
| `rarity dicision` | 1 | 12 | int | 0 … 1e+06（5 个不同值） |
| `level dicision` | 1 | 15 | int/str | 0 … 1e+06（6 个不同值） |
| `reward exp inout count weight` | 1 | 13 | float | 1 … 3.1（13 个不同值） |
| `ultimate difficulty point` | 1 | 2 | int | 100 … 300（2 个不同值） |
| `ultimate reward prob` | 1 | 44 | int | 0 … 10000（35 个不同值） |
| `bp table` | 1 | 150 | int | 5 … 1400（34 个不同值） |
| `blood point` | 1 | 86 | int/str | 1 … 240（27 个不同值） |
| `weapon grade rate` | 1 | 1 | float | 0.7 … 0.7（1 个不同值） |
| `armor grade rate` | 1 | 1 | float | 0.7 … 0.7（1 个不同值） |
| `server` | 1 | 571 | int/ref/str | 0 … 59（43 个不同值）<br>例：`洛兰` |
| `consume items` | 1 | 54 | int | -1 … 5000（6 个不同值） |
| `fairy items` | 1 | 27 | int | -1 … 5000（6 个不同值） |
| `improve items` | 1 | 27 | int | -1 … 5000（6 个不同值） |
| `special items` | 1 | 29 | int/str | 1 … 5000（5 个不同值） |
| `1st link character info` | 1 | 7 | int | 0 … 70（3 个不同值） |
| `2nd link character info` | 1 | 7 | int | 0 … 59（6 个不同值） |
| `mode path` | 1 | 1 | str | `UI/Chat/DoubleChat1.ui` |
| `new page` | 1 | 0 |  | — |
| `new tab` | 1 | 19 | int | -1 … 41（19 个不同值） |
| `china usable period change` | 1 | 180 | int | 0 … 2.68101e+06（53 个不同值） |
| `sound tag` | 1 | 3 | str | `CLICK_BUTTON2`、`BUY_ITEM`、`ABILITY_UP_ITEM` |
| `buff` | 1 | 0 |  | — |
| `plus_goldcard` | 1 | 2 | int | 10 … 364（2 个不同值） |
| `buff_service` | 1 | 23 | int | 0 … 364（5 个不同值） |
| `lottery_onemore` | 1 | 90 | int | 8 … 7866（90 个不同值） |
| `auto_repair` | 1 | 2 | int | 6 … 364（2 个不同值） |
| `lottery_fastbreak` | 1 | 3 | int/str | 60 … 364（2 个不同值） |
| `creature seal item` | 1 | 1 | int | 2.68204e+06 … 2.68204e+06（1 个不同值） |
| `creature trade system` | 1 | 125 | int | 1 … 86（62 个不同值） |
| `need wax count` | 1 | 20 | int | -1 … 23（10 个不同值） |
| `dblog buyitem` | 1 | 296 | int/str | 27116 … 2.74925e+06（143 个不同值） |
| `dblog getitem` | 1 | 282 | str/int | 2.68051e+06 … 2.74924e+06（140 个不同值） |
| `equipment list` | 1 | 0 |  | — |
| `equipment type` | 1 | 1 | str | `[coat]` |
| `socket info` | 1 | 2 | str | `[C socket]` |
| `event message` | 1 | 273 | int/str | 0 … 255（51 个不同值） |
| `event list` | 1 | 1 | int | 77 … 77（1 个不同值） |
| `type1 title` | 1 | 1 | str | `系统活动` |
| `type2 title` | 1 | 1 | str | `新增活动` |
| `type3 title` | 1 | 1 | str | `삶땡코휭` |
| `type4 title` | 1 | 1 | str | `     地下城与勇士消息` |
| `event spec` | 1 | 72 | str/int | -8 … 99（14 个不同值） |
| `exception` | 1 | 83 | int/str | 0 … 11007（29 个不同值） |
| `get exp in villiage term` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `get exp in villiage fatigue` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `get exp in viliage param` | 1 | 361 | int/str | 0 … 1326（261 个不同值） |
| `gold skill data` | 1 | 12 | int | 1 … 20575（11 个不同值） |
| `passive object index` | 1 | 3 | int | 12069 … 12071（3 个不同值） |
| `damage info` | 1 | 140 | int | 0 … 12000（139 个不同值） |
| `lower charac level up reward item to upper` | 1 | 39 | int/str | 0 … 2.74905e+06（6 个不同值） |
| `add member reward item to upper` | 1 | 12 | int/str | 0 … 2.74904e+06（3 个不同值） |
| `add member reward item to lower` | 1 | 12 | int/str | 0 … 2.74905e+06（3 个不同值） |
| `lower ten level count reward item` | 1 | 13 | int/str | 0 … 2.74905e+06（4 个不同值） |
| `lower level up reward item to upper` | 1 | 0 |  | — |
| `lower level up reward item to lower` | 1 | 0 |  | — |
| `exp_bonus` | 1 | 0 |  | — |
| `grade 1` | 1 | 4 | int | 2 … 5（4 个不同值） |
| `grade 2` | 1 | 3 | int | 2 … 4（3 个不同值） |
| `grade 3` | 1 | 2 | int | 2 … 3（2 个不同值） |
| `footctrl_penelty` | 1 | 0 |  | — |
| `turn on with quest` | 1 | 12 | int | 3 … 5344（6 个不同值） |
| `turn off with quest` | 1 | 16 | int/str | 3 … 5347（6 个不同值） |
| `quest` | 1 | 48 | int | -1 … 20576（6 个不同值） |
| `common schedule` | 1 | 17 | int | -1 … 11（10 个不同值） |
| `dungeon minimap` | 1 | 20 | int/str | 0 … 3505（14 个不同值） |
| `schedule` | 1 | 65 | str/int | 0 … 21（7 个不同值） |
| `reset item` | 1 | 608 | int/str | 2.68044e+06 … 2.74932e+06（303 个不同值） |
| `refill item` | 1 | 24 | int/str | 0 … 2.74924e+06（12 个不同值） |
| `limit item usage info` | 1 | 148 | int/str | 0 … 2.74914e+06（54 个不同值） |
| `setting` | 1 | 0 |  | — |
| `battle dialog list` | 1 | 0 |  | — |
| `prohibited stackable item index` | 1 | 8 | str/int | 10 … 2.74914e+06（3 个不同值） |
| `system message time` | 1 | 168 | str/int | 0 … 30（30 个不同值） |
| `undeletable item` | 1 | 7 | int/str | 4237 … 4277（5 个不同值） |
| `bonus` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `fire resistance` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `water resistance` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `dark resistance` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `light resistance` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `id` | 1 | 1 | int | 4 … 4（1 个不同值） |
| `condition match` | 1 | 18 | int | 0 … 8（8 个不同值） |
| `condition reward` | 1 | 18 | int | 1 … 2.68192e+06（14 个不同值） |
| `dead tower slave hp equalization` | 1 | 1 | float | 0.2 … 0.2（1 个不同值） |
| `dead tower skill damage equalization rate` | 1 | 1 | float | 0.75 … 0.75（1 个不同值） |
| `dead tower high skill initial cool time rate` | 1 | 2 | float | 1 … 1（1 个不同值） |
| `dead tower recovery` | 1 | 12 | int | 0 … 90（8 个不同值） |
| `dead tower recovery max stair` | 1 | 1 | int | 40 … 40（1 个不同值） |
| `dead tower gunner hit delay rate` | 1 | 1 | float | 0.7 … 0.7（1 个不同值） |
| `dead tower gunner stuck rate` | 1 | 1 | float | 10 … 10（1 个不同值） |
| `dead tower weapon grade` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `dead tower armor grade` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `dead tower apc active property` | 1 | 17 | int | 0 … 30（2 个不同值） |
| `dead tower apc stuck rate` | 1 | 2 | int/str | -40 … -40（1 个不同值） |
| `dead tower equalization` | 1 | 1287 | float/int | 0.37 … 239.8（391 个不同值） |
| `dead tower apc equalization` | 1 | 1287 | float/int | 0.259 … 300.35（445 个不同值） |
| `dead tower monster equalization` | 1 | 1287 | float/int | 0.37 … 120.14（353 个不同值） |
| `dialog on map start` | 1 | 2 | int/ref | 1 … 1（1 个不同值）<br>例：` <apc::-1>我是死神， 渴望和强者对决的人啊， 欢迎你来到死亡国度……` |
| `dialog on map complete` | 1 | 2 | int/ref | 1 … 1（1 个不同值）<br>例：` <apc::-1>嗯， 表现马马虎虎， 上去吧。` |
| `npc image index pair` | 1 | 113 | int/str | 0 … 1001（69 个不同值） |
| `apc image index pair` | 1 | 57 | int/str | -2 … 26502（43 个不同值） |
| `monster image index pair` | 1 | 93 | int/str | -2 … 63020（82 个不同值） |
| `npc illust image index pair` | 1 | 1 | str | `Interface/NPC_Dialog_Face_Favor.img` |
| `foreign npc image index pair` | 1 | 10 | str/int | 1 … 1010（4 个不同值） |
| `common trap explosion` | 1 | 4 | int | 100 … 190（4 个不同值） |
| `cube index` | 1 | 11 | int/str | 3037 … 3037（1 个不同值） |
| `legacy info` | 1 | 14 | int | 1 … 24007（9 个不同值） |
| `skill info` | 1 | 9 | int/str | 1 … 179（5 个不同值） |
| `skill prob` | 1 | 2 | float | 1 … 5（2 个不同值） |
| `cube creation const` | 1 | 7 | float/int | 1 … 150（7 个不同值） |
| `additional result` | 1 | 14 | int | 0 … 3260（11 个不同值） |
| `additional result const` | 1 | 21 | int/float | 0 … 100（12 个不同值） |
| `avatar disjoint info` | 1 | 0 |  | — |
| `avatar disjoint for parts info` | 1 | 27 | int | 2.559e+06 … 2.55902e+06（13 个不同值） |
| `effect file levels` | 1 | 10 | int/str | 0 … 4（5 个不同值） |
| `emoticon tag` | 1 | 139 | str | `$END`、`/감사`、`ぃ` |
| `emoticon animation info` | 1 | 132 | str/int | 0 … 1（2 个不同值） |
| `emotion info` | 1 | 90 | str/int | 0 … 9（10 个不同值） |
| `grade_0` | 1 | 100 | int | 141 … 32320（100 个不同值） |
| `grade_1` | 1 | 100 | int | 62 … 32661（100 个不同值） |
| `grade_2` | 1 | 100 | int | 129 … 32464（100 个不同值） |
| `grade_3` | 1 | 100 | int | 287 … 32357（100 个不同值） |
| `grade_4` | 1 | 100 | int | 357 … 31821（97 个不同值） |
| `equipment part set` | 1 | 34 | int/str/ref | 0 … 2（2 个不同值）<br>例：`高级装扮帽子` |
| `durability decrease rate` | 1 | 3 | int | 7 … 20（3 个不同值） |
| `skill durability decrease rate` | 1 | 1 | float | 0.6 … 0.6（1 个不同值） |
| `test channel server info` | 1 | 2 | ref/int | 7001 … 7001（1 个不同值）<br>例：`121.14.107.176` |
| `first channel server info` | 1 | 2 | ref/int | 7001 … 7001（1 个不同值）<br>例：`121.14.107.176` |
| `real channel server info` | 1 | 2 | ref/int | 7001 … 7001（1 个不同值）<br>例：`121.14.107.176` |
| `196 channel server info` | 1 | 2 | ref/int | 7001 … 7001（1 个不同值）<br>例：`121.14.107.176` |
| `devzone channel server info` | 1 | 2 | str/int | 7001 … 7001（1 个不同值） |
| `equipment weight constant` | 1 | 2 | float | 0 … 1.3（2 个不同值） |
| `damage fomula constant` | 1 | 26 | float/int | 0 … 10000（13 个不同值） |
| `summoned monster status up rate` | 1 | 4 | float | 0.1 … 0.1（1 个不同值） |
| `gunner dash attack speed revision` | 1 | 6 | int/float | 0.2 … 850（4 个不同值） |
| `divine armor defense constant` | 1 | 1 | int | 800 … 800（1 个不同值） |
| `hit recovery max` | 1 | 2 | int | 2000 … 3000（2 个不同值） |
| `hit delay time max` | 1 | 2 | int | 500 … 500（1 个不同值） |
| `hit delay time min` | 1 | 2 | int | 0 … 0（1 个不同值） |
| `stand up invincible time` | 1 | 2 | int | 500 … 700（2 个不同值） |
| `stuck rate` | 1 | 4 | str/float | 0.5 … 1（2 个不同值） |
| `pvp equalization` | 1 | 1386 | float | 0.5 … 70.33（370 个不同值） |
| `pvp equalization for tournament` | 1 | 1386 | float | 0.5 … 70.33（370 个不同值） |
| `pvp equalization for apc` | 1 | 1386 | float/int | 0.5 … 562.64（429 个不同值） |
| `pvp slave hp equalization monster` | 1 | 1 | float | 0.2 … 0.2（1 个不同值） |
| `pvp slave hp equalization passive` | 1 | 1 | float | 0.4 … 0.4（1 个不同值） |
| `pvp slave hp equalization for tournament monster` | 1 | 1 | float | 0.175 … 0.175（1 个不同值） |
| `pvp slave hp equalization for tournament passive` | 1 | 1 | float | 0.35 … 0.35（1 个不同值） |
| `pvp skill damage equalization rate` | 1 | 1 | float | 0.75 … 0.75（1 个不同值） |
| `pvp high skill initial cool time rate` | 1 | 2 | float | 0.7 … 0.7（1 个不同值） |
| `tutorial message` | 1 | 4 | ref | `<4::etcparameter_tutormsg_0>`、`<4::etcparameter_tutormsg_1>`、`<4::etcparameter_tutormsg_2>`<br>例：`〈Z〉键是基本技能键` |
| `prohibited name` | 1 | 79 | ref | `<4::etcparameter_prohibited_name_0>`、`<4::etcparameter_prohibited_name_1>`、`<4::etcparameter_prohibited_name_2>`<br>例：`海岚` |
| `pvp serial lose prevetion` | 1 | 20 | float | -3 … 20（11 个不同值） |
| `pvp defense bonus` | 1 | 13 | int/float | 0 … 50（12 个不同值） |
| `upgrade effect` | 1 | 301 | int/str | 0 … 1200（23 个不同值） |
| `light server monster move speed` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster attack speed` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster hitrecovery` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster hpmax` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster physical attack` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster physical defence` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster magical attack` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `light server monster magical defence` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `image download url` | 1 | 1 | str | `d-fighter.nefficient.co.kr/samsungdnf/neople/dnf` |
| `grow video download url` | 1 | 1 | str | `d-fighter.nefficient.co.kr/samsungdnf/neople/Cla` |
| `assault equalization` | 1 | 1386 | float | 0.48 … 14（211 个不同值） |
| `assault extra revision` | 1 | 5 | float | 0.4 … 0.75（3 个不同值） |
| `first loading max` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `tournament mp rate` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `pvp stuck bonus by damage motion time` | 1 | 6 | float/int | 0.8 … 2000（5 个不同值） |
| `pvp hit recovery bonus by damage motion time` | 1 | 6 | float/int | 1 … 2000（4 个不同值） |
| `boss monster hpregen rate` | 1 | 2 | float | 0.15 … 0.6（2 个不同值） |
| `stat random variation` | 1 | 30 | int | 4 … 20（5 个不同值） |
| `season2 upgrade effect` | 1 | 384 | int/str | 0 … 500（28 个不同值） |
| `pvp avatar cooltime` | 1 | 1 | int | 3000 … 3000（1 个不同值） |
| `pvp title cooltime` | 1 | 1 | int | 3000 … 3000（1 个不同值） |
| `max hit object` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `pvp character weight rate` | 1 | 8 | float | 0.9 … 1.1（3 个不同值） |
| `pvp item weight rate` | 1 | 5 | float | 0.75 … 1.6（5 个不同值） |
| `skill damage base parameter dungeon` | 1 | 700 | int | 1 … 1428（466 个不同值） |
| `skill damage base parameter pvp` | 1 | 700 | int | 1 … 973（399 个不同值） |
| `pvp standing combo hp rate` | 1 | 1 | int | 250 … 250（1 个不同值） |
| `pvp standing combo knockback pixel` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `pvp standing combo push aside` | 1 | 1 | int | 300 … 300（1 个不同值） |
| `pvp standing combo life up` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `pvp gravity reset delay time` | 1 | 1 | int | 2000 … 2000（1 个不同值） |
| `pvp standing combo damage reset delay time` | 1 | 1 | int | 1800 … 1800（1 个不同值） |
| `dnf league record message` | 1 | 1 | ref | `<4::dnf_league_record_msg>`<br>例：`不使用` |
| `dnf league broadcast message` | 1 | 1 | ref | `<4::dnf_league_broadcasting_msg>`<br>例：`不使用` |
| `command customzing explain` | 1 | 2 | ref | `<4::command_customzing_explain>`、`<4::command_customzing_warning>`<br>例：`可输入的指令 : →←↑↓、〈Z〉 、〈X〉、〈C〉 、空格键。\n指令的最后一个按键不能为方向键。\n部分技能指令不可更改。` |
| `finish system setup` | 1 | 0 |  | — |
| `reserved var` | 1 | 18 | str | `stage`、`cut_scene`、`finish_system` |
| `time line` | 1 | 40 | str/int | 0 … 2650（7 个不同值） |
| `finish system success effects` | 1 | 0 |  | — |
| `finish system fail effects` | 1 | 0 |  | — |
| `cut scene moving point` | 1 | 0 |  | — |
| `cut scene image index` | 1 | 101 | int/str | 0 … 31（32 个不同值） |
| `first` | 1 | 2 | str | `test`、`리볼버팡` |
| `cain` | 1 | 0 |  | — |
| `diregie` | 1 | 0 |  | — |
| `siroco` | 1 | 0 |  | — |
| `prey` | 1 | 0 |  | — |
| `casillas` | 1 | 0 |  | — |
| `hilder` | 1 | 0 |  | — |
| `ruke` | 1 | 0 |  | — |
| `seria` | 1 | 1 | str | `엘페` |
| `anton` | 1 | 0 |  | — |
| `roxy` | 1 | 0 |  | — |
| `bakal` | 1 | 0 |  | — |
| `ozma` | 1 | 1 | str | `[/ozma�` |
| `gold limit from level` | 1 | 204 | int/str | 0 … 3e+08（147 个不同值） |
| `guild fund condition` | 1 | 4 | int/float | 0.01 … 100（4 个不同值） |
| `today guild member weight` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `guild create cost` | 1 | 1 | int | 300000 … 300000（1 个不同值） |
| `guild levelup cost` | 1 | 51 | int | 1 … 1.8515e+07（51 个不同值） |
| `guild levelup price` | 1 | 288 | int | 5 … 1851（241 个不同值） |
| `guild point acquirement ratio` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `guild exp prob` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `guild exp weight` | 1 | 15 | int | 1 … 200（15 个不同值） |
| `guild exp member weight` | 1 | 32 | int/float | 1 … 300（32 个不同值） |
| `guild mail` | 1 | 1 | int | 50000 … 50000（1 个不同值） |
| `guild level demand for agit` | 1 | 1 | int | 4 … 4（1 个不同值） |
| `guild level demand for buying guild exp book` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `guild exp book` | 1 | 6 | int | 1200 … 20000（6 个不同值） |
| `agit upgrade info` | 1 | 20 | int | 1 … 2e+06（16 个不同值） |
| `guild storage upgrade info` | 1 | 15 | int | 8 … 2.3e+06（11 个不同值） |
| `guild parameter end` | 1 | 1 | str | `S` |
| `sub type` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `integer` | 1 | 10 | int | -1 … 1050（8 个不同值） |
| `string` | 1 | 7 | str | `Character/Gunner/Particle/UpAttackRevolver.ptl`、`Character/Gunner/Particle/DownAttackRevolver.ptl`、`Character/Gunner/Particle/JumpAttackRevolver.ptl` |
| `hellparty basic values` | 1 | 19 | int | 0 … 10000（13 个不同值） |
| `difficulty` | 1 | 31 | int/str | 0 … 70（11 个不同值） |
| `hellparty monster group` | 1 | 910 | int | 0 … 62504（97 个不同值） |
| `hellparty script end` | 1 | 0 |  | — |
| `count` | 1 | 1 | int | 6 … 6（1 个不同值） |
| `igalist` | 1 | 30 | int/str | 0 … 9（8 个不同值） |
| `one byte range` | 1 | 2 | str | `0x00`、`0x20` |
| `one byte` | 1 | 18 | str | `0x7F`、`0x25`、`0x5C` |
| `two byte range` | 1 | 0 |  | — |
| `two byte` | 1 | 2 | str | `[/two`、`bytez` |
| `drop kind prob` | 1 | 2 | int | 0 … 10000（2 个不同值） |
| `drop item type prob` | 1 | 4 | int | 0 … 9000（3 个不同值） |
| `dungeon difficulty gold drop bonusrate` | 1 | 5 | float | 1 … 1.8（5 个不同值） |
| `reward item rate per map max count` | 1 | 10 | int | 1 … 6000（10 个不同值） |
| `gold card cost table` | 1 | 198 | int | 1 … 17500（198 个不同值） |
| `gold card create rate` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `gold card blank item` | 1 | 18 | int | 1 … 7279（11 个不同值） |
| `pcroom card blank item` | 1 | 3 | int | 1 … 7454（3 个不同值） |
| `gold card blank item exclusion dungeon index` | 1 | 10 | int | 1 … 3502（10 个不同值） |
| `gold card blank item level section` | 1 | 119 | int | 1 … 2.74924e+06（33 个不同值） |
| `gold drop ref table` | 1 | 297 | int | 1 … 1932（187 个不同值） |
| `control of gold drop amount rate` | 1 | 10 | int/float | 0.82 … 8（10 个不同值） |
| `control of gold drop amount rate per level` | 1 | 198 | int | 1 … 1000（101 个不同值） |
| `control of equipment drop prob` | 1 | 10 | int/float | 0.82 … 8（10 个不同值） |
| `control of equipment drop prob per level range` | 1 | 7 | int | 0 … 1000（2 个不同值） |
| `control of durability decrease rate` | 1 | 10 | int/float | 1.1 … 10（8 个不同值） |
| `dungeon difficulty drop prob` | 1 | 28 | int | 0 … 1000（24 个不同值） |
| `master type` | 1 | 2 | int/str | 10 … 10（1 个不同值） |
| `type addition` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `reverse desc` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `material type` | 1 | 2 | int/str | 0 … 0（1 个不同值） |
| `weapon type` | 1 | 5 | int/str | 0 … 10（2 个不同值） |
| `armor type` | 1 | 5 | int/str | 0 … 211（3 个不同值） |
| `item type` | 1 | 6 | int/str | 0 … 10（2 个不同值） |
| `job info` | 1 | 2 | int/ref | 0 … 0（1 个不同值）<br>例：`    鬼剑士也称‘鬼手’， 左手常戴着抑制鬼神的封印铁链。\n    鬼剑士拥有神秘的鬼神力量和较强的暗属性抗性， 善用刀剑和钝器同时攻击多个敌人， 是近战型职业； 推荐穿戴重甲。\n    当角色达到Lv18时， 可以转职为以下职业 :\n\n        <剑魂>\n    不屈服鬼神的妨碍， 穷其毕生钻习武器极限威力的鬼剑士。\n  - 善用光剑攻击敌人。\n  - 可以把各类武器精通技能提升到极限。\n\n        <狂战士>\n    被卡赞瘟疫感染的鬼剑士。\n  - 掌握暴走模式和血气攻击技能。\n  - 独特的死亡抗拒可以使他们远离死亡威胁。\n\n        <鬼泣>\n    被鬼神之力魅惑， 解开封印锁链的鬼剑士。\n  - 拥有极高的暗属性抗性。\n  - 能利用黑暗的力量掌握到多种鬼神技能。\n\n        <阿修罗>\n    为成为波动专家， 甘愿牺牲自己眼睛的鬼剑士。\n  - 善用波动剑攻击敌人。\n  - 拥有独特的板甲专精和邪光斩技能。` |
| `part set index` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `avatar select ability` | 1 | 72 | str/int | 3 … 9000（13 个不同值） |
| `all stat` | 1 | 3 | str/int | 6 … 6（1 个不同值） |
| `all elemental resistance` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `all activestatus resistance` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `jump power` | 1 | 1 | int | 11 … 11（1 个不同值） |
| `equipment magical defense` | 1 | 2 | int | 440 … 440（1 个不同值） |
| `equipment physical defense` | 1 | 2 | int | 440 … 440（1 个不同值） |
| `hp regen speed` | 1 | 1 | int | 45 … 45（1 个不同值） |
| `mp regen speed` | 1 | 1 | int | 9 … 9（1 个不同值） |
| `china` | 1 | 2475 | int | 0 … 100（100 个不同值） |
| `selectable character premium` | 1 | 153 | int/str | -1 … 2.68221e+06（39 个不同值） |
| `nametag` | 1 | 144 | int/str | -1 … 2.68132e+06（33 个不同值） |
| `charac premium package` | 1 | 9 | int/str | 0 … 2.68201e+06（7 个不同值） |
| `buy restrict item` | 1 | 4 | int | 1 … 100782（3 个不同值） |
| `gift only` | 1 | 4 | int | 117422 … 117425（4 个不同值） |
| `max gift count` | 1 | 2 | int/str | 10 … 10（1 个不同值） |
| `immediately adaptive product` | 1 | 11 | int | 117412 … 117467（11 个不同值） |
| `come in speed` | 1 | 3 | int | 15 … 800（3 个不同值） |
| `min x pos` | 1 | 1 | int | 428 … 428（1 个不同值） |
| `start wating time` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `flicker` | 1 | 3 | int | 2 … 500（3 个不同值） |
| `window pos` | 1 | 2 | int | 290 … 454（2 个不同值） |
| `tab rect` | 1 | 4 | int | 0 … 212（3 个不同值） |
| `tab gap` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `index` | 1 | 1 | int | 17 … 17（1 个不同值） |
| `can not give item` | 1 | 4 | int | 7680 … 24151（4 个不同值） |
| `bad` | 1 | 2 | int | 1 … 8046（2 个不同值） |
| `good` | 1 | 2 | int | 2 … 8047（2 个不同值） |
| `common dungeon index` | 1 | 6 | int | -2 … 11007（6 个不同值） |
| `channel name` | 1 | 1 | ref | `<4::party_matching_channel_1>`<br>例：`格兰之森` |
| `region name` | 1 | 1 | ref | `<4::party_matching_region_1>`<br>例：`洛兰/格兰之森` |
| `dungeon index` | 1 | 11 | int | 0 … 1000（11 个不同值） |
| `victorious reward time` | 1 | 1 | int | 60 … 60（1 个不同值） |
| `straight victory penalty` | 1 | 28 | int | 0 … 9999（18 个不同值） |
| `straight victory break bonus` | 1 | 51 | int | 0 … 40（40 个不同值） |
| `power join cost` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `power rejoin panalty` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `power join guild level` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `power join quest` | 1 | 1 | int | 101 … 101（1 个不同值） |
| `kill point to end power war` | 1 | 1 | int | 9999 … 9999（1 个不同值） |
| `easy assault range` | 1 | 1 | int | 400 … 400（1 个不同值） |
| `exp reward` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `ghost revival base time` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `respon penalty time` | 1 | 1 | int | 120 … 120（1 个不同值） |
| `refresh power war process info` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `power up ratio` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `power up assault count` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `power up assault victory ratio` | 1 | 1 | int | 59 … 59（1 个不同值） |
| `power up generate period` | 1 | 1 | int | 7 … 7（1 个不同值） |
| `power up noti time` | 1 | 8 | int | 5 … 300（8 个不同值） |
| `straight victories` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `abuser ban time` | 1 | 1 | int | 15 … 15（1 个不同值） |
| `item initial cooltime` | 1 | 1 | int | 25000 … 25000（1 个不同值） |
| `powerwar enter level limit` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `powerwar enter age limit` | 1 | 1 | int | 12 … 12（1 个不同值） |
| `power up point mod` | 1 | 1 | int | 2000 … 2000（1 个不同值） |
| `power join cost modify` | 1 | 6 | int | 100000 … 2e+06（6 个不同值） |
| `kill count effect range` | 1 | 20 | int | 50 … 9999（19 个不同值） |
| `basic powerwar point` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `first grade bonus powerwar point` | 1 | 1 | int | 500 … 500（1 个不同值） |
| `ranking bonus grade` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `ranking bonus decrease point` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `decrease powerwar point per day` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `required user powerwar point 4 dungeon` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `power war dungeon info` | 1 | 2 | int | 2 … 7（2 个不同值） |
| `power up bonus` | 1 | 10 | int | 200 … 6000（4 个不同值） |
| `pc room bonus` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `powerwar point multiple number` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `time assault super power state on join powerwar` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `time assault super power state after powerwar` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `power war channel` | 1 | 52 | int | 1 … 99（23 个不同值） |
| `power parameter end` | 1 | 1 | str | `i�` |
| `overequip list` | 1 | 26 | str/int | 1 … 9（5 个不同值） |
| `returnitem list` | 1 | 2 | int | 1 … 14（2 个不同值） |
| `attr` | 1 | 1 | str | `[bonus]` |
| `term` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `items` | 1 | 4 | int | 8 … 150（4 个不同值） |
| `fatigue` | 1 | 1 | int | 25 … 25（1 个不同值） |
| `apply date` | 1 | 1 | int | -1 … -1（1 个不同值） |
| `exp` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `gold bonus` | 1 | 1 | str | `[true]` |
| `over equipinfo` | 1 | 3 | int | 1 … 5（2 个不同值） |
| `return iteminfo` | 1 | 3 | int | 1 … 10（2 个不同值） |
| `name` | 1 | 1 | str | `프리미엄 피시방 보너스` |
| `expire time` | 1 | 1 | int | 1.1892e+09 … 1.1892e+09（1 个不同值） |
| `unlimit fatigue` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `apply target server` | 1 | 1 | str | `self` |
| `over skill` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `cerashop discount rate` | 1 | 1 | int | 20 … 20（1 个不同值） |
| `pvp map order` | 1 | 8 | int | 50000 … 50042（8 个不同值） |
| `pvp map basic data` | 1 | 7 | int | 0 … 50000（3 个不同值） |
| `ai list` | 1 | 30 | int/ref | 0 … 20302（12 个不同值）<br>例：`鬼剑士` |
| `combo` | 1 | 11 | int/ref/str | 0 … 1000（6 个不同值）<br>例：`[Lv18]基本1` |
| `pvp experience max grade` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `pvp experience` | 1 | 60 | int | 1 … 1e+07（60 个不同值） |
| `pvp experience loss` | 1 | 2 | int | 29 … 7000（2 个不同值） |
| `pvp rank rate grade` | 1 | 1 | int | 20 … 20（1 个不同值） |
| `pvp rank rate` | 1 | 5 | int | 10 … 150（5 个不同值） |
| `pvp normal battle time` | 1 | 1 | int | 180000 … 180000（1 个不同值） |
| `pvp deathmatch battle time` | 1 | 1 | int | 600000 … 600000（1 个不同值） |
| `pvp relay battle time` | 1 | 1 | int | 120000 … 120000（1 个不同值） |
| `pvp normal battle time for tournament` | 1 | 1 | int | 240000 … 240000（1 个不同值） |
| `pvp deathmatch battle time for tournament` | 1 | 1 | int | 600000 … 600000（1 个不同值） |
| `pvp relay battle time for tournament` | 1 | 1 | int | 180000 … 180000（1 个不同值） |
| `dungeon clear time average` | 1 | 1568 | int | 1 … 1.336e+06（457 个不同值） |
| `dungeon clear time reduction bonus` | 1 | 8 | int | 0 … 30000（4 个不同值） |
| `rank grade` | 1 | 8 | int | 61 … 99（8 个不同值） |
| `combo interval boundaries` | 1 | 160 | int | 0 … 99000（35 个不同值） |
| `combo practice bonus inerval` | 1 | 1 | int | 1100 … 1100（1 个不同值） |
| `recycle item` | 1 | 1 | int | 2.74912e+06 … 2.74912e+06（1 个不同值） |
| `point per recycle item` | 1 | 2 | int | 1 … 8（2 个不同值） |
| `reward item` | 1 | 15 | int | 1 … 2.74912e+06（11 个不同值） |
| `extended rarity weight` | 1 | 6 | int | 0 … 1（2 个不同值） |
| `common cool time` | 1 | 1 | int | 180000 … 180000（1 个不同值） |
| `ridable info` | 1 | 60 | int/ref/str | 0 … 300000（23 个不同值）<br>例：`哥布林弓手` |
| `ridable quest world drop` | 1 | 406 | int | -1 … 2.68081e+06（103 个不同值） |
| `ridable event end` | 1 | 1 | str | `O` |
| `start` | 1 | 0 |  | — |
| `pos_description` | 1 | 1 | str | `설산윗던` |
| `town` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `area` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `pos` | 1 | 2 | int | 442 … 446（2 个不同值） |
| `eplp wait time` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `price random` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `cash user stackable count` | 1 | 1 | int | 200 … 200（1 个不同值） |
| `dungeon npc` | 1 | 78 | int | 1 … 10000（25 个不同值） |
| `level section` | 1 | 21 | int | 0 … 80（20 个不同值） |
| `level npc` | 1 | 147 | int | 0 … 8000（25 个不同值） |
| `npc` | 1 | 1 | int | 1002 … 1002（1 个不同值） |
| `cash item` | 1 | 1358 | int | 0 … 2.61003e+06（250 个不同值） |
| `secret shop end` | 1 | 1 | str | `K` |
| `version` | 1 | 4 | int | 0 … 251（3 个不同值） |
| `clear exp bonusrate` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `monster exp bonusrate` | 1 | 1 | float | 1 … 1（1 个不同值） |
| `party user number exp bonusrate` | 1 | 4 | float | 1 … 2.5（4 个不同值） |
| `dungeon difficulty exp bonusrate` | 1 | 5 | float | 1 … 2.4（5 个不同值） |
| `clear rank exp bonusrate` | 1 | 5 | float | 0.05 … 0.3（5 个不同值） |
| `drop prob number` | 1 | 1 | int | 3 … 3（1 个不同值） |
| `party user number drop bonusrate` | 1 | 4 | float | 1 … 1.6（4 个不同值） |
| `drop bonusrate of monster kind` | 1 | 4 | float | 1 … 4（3 个不同值） |
| `result reward prob number` | 1 | 1 | int | 6 … 6（1 个不同值） |
| `result reward prob` | 1 | 18 | int | 1 … 3500（17 个不同值） |
| `dungeon difficulty reward bonusrate` | 1 | 5 | float | 1 … 1.8（5 个不同值） |
| `party user number reward bonusrate` | 1 | 4 | float | 1 … 1.6（4 个不同值） |
| `basis of item dicision` | 1 | 1 | int | 2500 … 2500（1 个不同值） |
| `basis of equipment rarity dicision` | 1 | 4 | int | 7000 … 10000（4 个不同值） |
| `basis of stackable rarity dicision` | 1 | 4 | int | 7000 … 10000（4 个不同值） |
| `upgrade with compound` | 1 | 6 | int | 4 … 9700（6 个不同值） |
| `increase abuse point` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `decrease abuse point` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `abuse point penalty` | 1 | 1 | int | 1000 … 1000（1 个不同值） |
| `decrease experience point` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `stamina recovery cost` | 1 | 99 | int | 0 … 129070（95 个不同值） |
| `upgrade with legacy` | 1 | 9 | int | 0 … 7400（8 个不同值） |
| `notice legacy with rarity` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `notice legacy with type` | 1 | 8 | str | `[hair avatar]`、`[breast avatar]`、`[face avatar]` |
| `notice legacy with upgrade` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `burning fatigue event param` | 1 | 60 | int | 0 … 255（14 个不同值） |
| `blackdiamond fatigue event param` | 1 | 36 | int | 0 … 255（15 个不同值） |
| `fatigue event param` | 1 | 36 | int | 0 … 255（15 个不同值） |
| `light server no` | 1 | 1 | int | 8 … 8（1 个不同值） |
| `light server notice` | 1 | 27 | int/ref | 0 … 22（10 个不同值）<br>例：`睡得好吗？ 呃……不会又熬夜了吧？` |
| `assault cost` | 1 | 99 | int | 0 … 103950（81 个不同值） |
| `assault channel` | 1 | 0 |  | — |
| `assault user runaway notice` | 1 | 1 | ref | `<4::assault_user_runaway_01>`<br>例：`[%s]不敌[%s]， 在对战中逃跑了` |
| `assault term panalty` | 1 | 1 | int | 2 … 2（1 个不同值） |
| `assault term panalty keep up time` | 1 | 1 | int | 300 … 300（1 个不同值） |
| `assault level panalty` | 1 | 1 | float | 0.23 … 0.23（1 个不同值） |
| `assault chaos point weight` | 1 | 20 | float/int | 0 … 0.9（20 个不同值） |
| `luck point` | 1 | 24 | int | 0 … 999999（23 个不同值） |
| `luck point deduction gap` | 1 | 8 | int | -99 … 99（8 个不同值） |
| `luck point deduction rare` | 1 | 24 | int | 1 … 8500（18 个不同值） |
| `luck point deduction unique` | 1 | 24 | int | 1 … 10000（13 个不同值） |
| `point per fatigue` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `event point per fatigue` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `point per play time` | 1 | 2 | int | 10 … 10（1 个不同值） |
| `unify server prefix` | 1 | 4 | str/int | 3 … 3（1 个不同值） |
| `damaged equipment ratio` | 1 | 1 | int | 100 … 100（1 个不同值） |
| `limit fatigue battery charging amount` | 1 | 1 | int | 20000 … 20000（1 个不同值） |
| `end level fatigue battery weight` | 1 | 1 | float | 0.1 … 0.1（1 个不同值） |
| `character level fatigue battery constance` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `limit fatigue battery level` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `min fatigue battery per buff active` | 1 | 1 | int | 156 … 156（1 个不同值） |
| `fatigue battery per grownup buff active` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `grownup buff per fatigue battery active` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `fatigue battery money amount` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `fatigue battery level for money active` | 1 | 1 | int | 99 … 99（1 个不同值） |
| `limit grownup buff cnt fatigue battery` | 1 | 99 | int | 79 … 235（4 个不同值） |
| `pc room party exp bonus rate` | 1 | 1 | float | 0.05 … 0.05（1 个不同值） |
| `escalade tutorial reward` | 1 | 3 | int | 30 … 3037（3 个不同值） |
| `server message index onoff` | 1 | 8 | int | 0 … 3（4 个不同值） |
| `server message index kind` | 1 | 8 | int | 0 … 3（4 个不同值） |
| `server message event kind` | 1 | 6 | int | 0 … 2（3 个不同值） |
| `price average` | 1 | 9 | int | 1 … 5000（7 个不同值） |
| `lotto cost` | 1 | 1 | int | 10000 … 10000（1 个不同值） |
| `jackpot` | 1 | 1 | int | 1200 … 1200（1 个不同值） |
| `admission increase` | 1 | 26 | int | 0 … 2300（26 个不同值） |
| `lotto point` | 1 | 26 | int | 1 … 13（13 个不同值） |
| `black list help parameter` | 1 | 2 | int | 20 … 30（2 个不同值） |
| `emblem compound info` | 1 | 35 | int | 1 … 2.55904e+06（22 个不同值） |
| `recipe upgrade table` | 1 | 1056 | int | 0 … 7000（48 个不同值） |
| `recipe amplify table` | 1 | 1056 | int | 0 … 10000（48 个不同值） |
| `recipe upgrade table 2nd` | 1 | 1056 | int | 0 … 7000（45 个不同值） |
| `recipe amplify table 2nd` | 1 | 1056 | int | 0 … 10000（46 个不同值） |
| `upper bind cube rate bonus` | 1 | 1 | int | 400 … 400（1 个不同值） |
| `full level reward` | 1 | 16 | int | 0 … 8004（16 个不同值） |
| `full level reward 2nd` | 1 | 6 | int | 10 … 4394（4 个不同值） |
| `member bonus fatigue limit` | 1 | 2 | int | 10 … 10（1 个不同值） |
| `dungeon inout time` | 1 | 5 | int | 0 … 11007（4 个不同值） |
| `premiun card cost` | 1 | 1 | float | 1.7 … 1.7（1 个不同值） |
| `premium card drop` | 1 | 20 | int | 1 … 31123（17 个不同值） |
| `premium rarity dicision` | 1 | 7 | int/str | 0 … 10002（6 个不同值） |
| `event button on item` | 1 | 2 | int | 2.68044e+06 … 2.68168e+06（2 个不同值） |
| `revenge dungeon reward card item` | 1 | 1 | int | 2.68067e+06 … 2.68067e+06（1 个不同值） |
| `clear count for revenge ticket` | 1 | 9 | int | 1 … 999999（9 个不同值） |
| `proper dungeon event param` | 1 | 15 | int | 1 … 2.74924e+06（7 个不同值） |
| `proper dungeon event reward type` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `second proper dungeon event param` | 1 | 6 | int | 1 … 2.74913e+06（4 个不同值） |
| `character` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `one byte skip char` | 1 | 11 | str | `0x26`、`0x2A`、`0x2D` |
| `two byte skip char` | 1 | 0 |  | — |
| `title balloon info` | 1 | 543 | int/str | -60 … 2.68149e+06（106 个不同值） |
| `level limit` | 1 | 1 | int | 70 … 70（1 个不同值） |
| `grade limit` | 1 | 2 | int | 2 … 10（2 个不同值） |
| `force move to place time` | 1 | 1 | int | 300 … 300（1 个不同值） |
| `refresh process info time` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `one side max user count` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `min user count` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `max buff count` | 1 | 1 | int | 10 … 10（1 个不同值） |
| `scheduler index` | 1 | 2 | int | 20 … 21（2 个不同值） |
| `tournament parameter end` | 1 | 0 |  | — |
| `explain` | 1 | 1 | ref | `<4::tutorialBook_explain_1>`<br>例：`    用方向键可以控制角色的移动。` |
| `rate` | 1 | 1 | int | 5 … 5（1 个不同值） |
| `time` | 1 | 1 | int | 5000 … 5000（1 个不同值） |
| `swordman` | 1 | 0 |  | — |
| `say` | 1 | 2 | int/ref | 0 … 0（1 个不同值）<br>例：`哼， 垃圾果然是垃圾。` |
| `fighter` | 1 | 0 |  | — |
| `gunner` | 1 | 0 |  | — |
| `mage` | 1 | 0 |  | — |
| `priest` | 1 | 0 |  | — |
| `atgunner` | 1 | 0 |  | — |
| `thief` | 1 | 0 |  | — |
| `atfighter` | 1 | 0 |  | — |
| `common` | 1 | 0 |  | — |
| `text` | 1 | 2 | int/ref | 0 … 0（1 个不同值）<br>例：`除掉所有的敌人后， 就可以进入下一个房间。` |
| `ani` | 1 | 2 | int | 0 … 61003（2 个不同值） |
| `guide` | 1 | 2 | int | 0 … 6（2 个不同值） |
| `link` | 1 | 6 | int | 0 … 230（6 个不同值） |
| `cond` | 1 | 5 | int | 0 … 1016（2 个不同值） |
| `no` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `priority` | 1 | 1 | str | `A` |
| `content` | 1 | 1 | ref | `<4::tutorialtip_contents_1>`<br>例：`- 鬼剑士 : 剑魂、 狂战士、 鬼泣、 阿修罗\n- 格斗家 : 散打、 街霸、 气功师、 柔道家\n- 神枪手 : 枪炮师、 漫游枪手、 机械师、 弹药专家\n- 魔法师 : 元素师、 召唤师、 战斗法师\n- 圣职者 : 圣骑士、 蓝拳圣使、 驱魔师` |
| `skill index` | 1 | 3 | int | 0 … 86（3 个不同值） |
| `flip type` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `start position` | 1 | 2 | int | -400 … 480（2 个不同值） |
| `ani file` | 1 | 1 | str | `etc/UltimateSkillAni/Ghost_Weapon.Ani` |
| `move dir` | 1 | 21 | int | -400 … 2000（8 个不同值） |
| `move dir observer` | 1 | 1 | int | -600 … -600（1 个不同值） |
| `onair only` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `server_id` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `reward_client` | 1 | 0 |  | — |
| `china pvp reward item` | 1 | 0 |  | — |
| `china growtype reward item` | 1 | 0 |  | — |
| `china awakeningtype reward item` | 1 | 0 |  | — |
| `attacked map info` | 1 | 24 | int/str | 0 … 50（5 个不同值） |
| `time table` | 1 | 12 | int | 1 … 23（12 个不同值） |
| `counter` | 1 | 12 | int | 12 … 12（1 个不同值） |
| `door fee` | 1 | 10 | int | 0 … 60000（7 个不同值） |
| `ban interval` | 1 | 1 | int | 180000 … 180000（1 个不同值） |
| `wararea dungeon` | 1 | 5 | int | 2000 … 2004（5 个不同值） |
| `kick point` | 1 | 1 | int | 500 … 500（1 个不同值） |
| `ready count` | 1 | 1 | int | 15000 … 15000（1 个不同值） |
| `wp penalty` | 1 | 1 | int | 50 … 50（1 个不同值） |
| `monster exp const` | 1 | 1 | float | 0.9 … 0.9（1 个不同值） |
| `wp per monster hp` | 1 | 25 | int | 0 … 100（10 个不同值） |
| `clear reward item` | 1 | 5 | str/int | 1 … 2.74903e+06（2 个不同值） |
| `white ip` | 1 | 390 | int | 1 … 255（110 个不同值） |
| `white port` | 1 | 4 | int/str | 80 … 80（1 个不同值） |
| `reward data` | 1 | 0 |  | — |
| `gage upgrade cost percent` | 1 | 1 | float | 0.8 … 0.8（1 个不同值） |
| `gage up rate` | 1 | 12 | int | 0 … 2500（12 个不同值） |
| `daily refill ticket` | 1 | 3 | str/int | 3 … 3（1 个不同值） |
| `ridable list` | 1 | 6 | int | 1 … 64610（6 个不同值） |
| `level info` | 1 | 0 |  | — |
| `sound effect` | 1 | 5 | str | `M_AD_ALTAR_NORMAL`、`M_AD_ALTAR_HUGEWAVE`、`M_AD_ALTAR_BOSS` |
| `star reset fee gold` | 1 | 22 | int | 0 … 30000（22 个不同值） |
| `ridable id` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `unit` | 1 | 0 |  | — |
| `tower` | 1 | 0 |  | — |
| `summon object` | 1 | 180 | int/str | 0 … 64631（43 个不同值） |
| `action define` | 1 | 464 | int | 0 … 40000（56 个不同值） |
| `if` | 1 | 1 | int | 60 … 60（1 个不同值） |
| `else` | 1 | 0 |  | — |

## 攻击判定 `.atk`（3,852 个文件，53 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `damage reaction` | 3,837 | 1,2 | str | `[damage]`、`[down]`、`[none]` |
| `attack type` | 3,809 | 1 | str | `[physic]`、`[magic]`、`[ignore defense]` |
| `elemental property` | 3,742 | 1 | str | `[no element]`、`[fire element]`、`[dark element]` |
| `hit info` | 3,571 | 4,5,3 | str/int/float | -8 … 500（72 个不同值） |
| `attack enemy` | 3,458 | 1 | int | 0 … 1（2 个不同值） |
| `hit wav` | 3,258 | 1,2 | str/int | 4 … 9（2 个不同值） |
| `lift up` | 3,200 | 1,2,3 | int/str | -1000 … 2000（60 个不同值） |
| `push aside` | 3,163 | 1 | int/str | -850 … 7100（58 个不同值） |
| `attack direction` | 3,049 | 1,2,3 | str | `[hit horizon]`、`[hit down]`、`[hit lift up]` |
| `weapon damage apply` | 3,007 | 1 | int/str | 0 … 1（2 个不同值） |
| `damage bonus` | 1,841 | 1,2,3 | int/float/str | -2300 … 5000（89 个不同值） |
| `active status` | 825 | 4,5,6 | int/str | 0 … 60000（80 个不同值） |
| `damage` | 686 | 1 | int | -1000 … 1e+06（94 个不同值） |
| `knuck back` | 541 | 1,2 | int/str | -1 … 1000（7 个不同值） |
| `absolute damage` | 167 | 1 | int | 0 … 40000（30 个不同值） |
| `attack friend` | 132 | 1 | int | -1 … 1（3 个不同值） |
| `stuck` | 124 | 1,2 | int/float/str | -1000 … 20（7 个不同值） |
| `bounce` | 119 | 1,2 | int/str | 1 … 100（3 个不同值） |
| `hit direction` | 73 | 1,2 | str | `[front]`、``[front]�`、``[frontQ�` |
| `monster damage rate` | 58 | 1 | float | 100 … 100（1 个不同值） |
| `pvp` | 48 | 0 |  | — |
| `mp drain` | 45 | 1 | int | 1 … 200（11 个不同值） |
| `attack myself` | 36 | 1 | int/str | -1 … 1（3 个不同值） |
| `is hit number increasing` | 28 | 1,2 | int/str | 0 … 4（2 个不同值） |
| `ignore weight` | 26 | 1 | int/str | 1 … 1（1 个不同值） |
| `max target hit number` | 26 | 1,2 | str/int | 1 … 1（1 个不同值） |
| `ignore super armor` | 13 | 1 | int/str | 1 … 1（1 个不同值） |
| `human damage rate` | 11 | 1 | float | 30 … 150（4 个不同值） |
| `hp drain` | 11 | 1,3 | int/str | 0 … 1（2 个不同值） |
| `weakness` | 9 | 2 | float/int | 1 … 100（6 个不同值） |
| `critical hit` | 5 | 1 | int/str/float | -1000 … 200（4 个不同值） |
| `fort damage rate` | 4 | 1 | float | 100 … 125（2 个不同值） |
| `ignore defense` | 4 | 1 | int | 1 … 1（1 个不同值） |
| `stuck prob increase` | 3 | 1 | int | 1 … 1（1 个不同值） |
| `force hit stun time` | 1 | 1 | int | 1000 … 1000（1 个不同值） |
| `slow` | 1 | 0 |  | — |
| `freeze` | 1 | 0 |  | — |
| `poison` | 1 | 0 |  | — |
| `stun` | 1 | 0 |  | — |
| `curse` | 1 | 0 |  | — |
| `blind` | 1 | 0 |  | — |
| `lightning` | 1 | 0 |  | — |
| `stone` | 1 | 0 |  | — |
| `sleep` | 1 | 0 |  | — |
| `deelement` | 1 | 0 |  | — |
| `deadlystrike` | 1 | 0 |  | — |
| `bleeding` | 1 | 0 |  | — |
| `haste` | 1 | 0 |  | — |
| `bless` | 1 | 0 |  | — |
| `element` | 1 | 0 |  | — |
| `confuse` | 1 | 0 |  | — |
| `hold` | 1 | 0 |  | — |
| `none` | 1 | 1 | str | `�` |

## 动作 `.act`（9,794 个文件，88 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `motion` | 9,644 | 0 |  | — |
| `behavior` | 5,658 | 0,1,2 | str | `/*`、`*/`、`[/BEHAVIOR�` |
| `trigger` | 5,620 | 0 |  | — |
| `base ani` | 2,142 | 2,3,1 | str/int | 1 … 2（2 个不同值） |
| `sub ani` | 989 | 3,6,15 | int/str | -20 … 200（42 个不同值） |
| `create passiveobject` | 317 | 0 |  | — |
| `destroy` | 238 | 1,2 | str | `[/BEHAVIOR�`、`[/BEHAVIO`、`[/BEHAVI���` |
| `set action` | 223 | 4,5,3 | str/int | 0 … 15（14 个不同值） |
| `sound` | 179 | 2,4,0 | str/int | 0 … 9（10 个不同值） |
| `speech` | 104 | 3,6,21 | int/ref | 0 … 100（17 个不同值）<br>例：`走啦！！！` |
| `particle` | 92 | 5,4,6 | int/str | -10 … 120（16 个不同值） |
| `attackrect` | 62 | 2,1 | str | `[RESET]`、`[/BEHAVIOR�`、`[/BEHAVIO4` |
| `set speed` | 60 | 0 |  | — |
| `summon monster` | 39 | 0 |  | — |
| `appendage` | 32 | 1 | int | 0 … 30000（11 个不同值） |
| `move speed` | 23 | 2,3 | str/float | -2000 … 2000（12 个不同值） |
| `shaking` | 21 | 2,3 | int/str | 1 … 2000（11 个不同值） |
| `change action file` | 21 | 2,3 | str/int | 0 … 2（2 个不同值） |
| `active status` | 21 | 7,6,9 | int/str | 0 … 500000（24 个不同值） |
| `restore` | 18 | 4,3,5 | str/int | -6000 … 100（11 个不同值） |
| `teleport` | 18 | 0 |  | — |
| `set direction` | 17 | 2,3 | str | `[RIGHT]`、`[/BEHAVIOR�`、`[TO` |
| `say speech` | 17 | 2,1,3 | ref/str | `<7::TreasureNamed_talk_00>`、`[/BEHAVIOR�`、`<7::CrimsonReaper_03>`<br>例：`机器恢复正常了……` |
| `send message` | 13 | 5,6,3 | int/str | 0 … 10000（9 个不同值） |
| `attack speed` | 12 | 2,3 | str/float | 4 … 100（7 个不同值） |
| `remove category` | 11 | 2,1 | str | `[FIXTURE]`、`[/BEHAVIO�`、`[/BEHAVIOU�` |
| `default attackinfo` | 11 | 1 | str | `../AttackInfo/Attack.atk`、`../AttackInfo/Dashattack.atk`、`../AttackInfo/GrenadeFly.atk` |
| `autoend` | 10 | 1 | int/str | 0 … 0（1 个不同值） |
| `change direction by target` | 9 | 1,2,3 | int/str | 0 … 1（2 个不同值） |
| `color change effect` | 8 | 0 |  | — |
| `physical attack` | 7 | 2,3 | str/float/int | 20 … 200（4 个不同值） |
| `add category` | 7 | 2,3,1 | str | `[FIXTURE]`、`[/BEHAVIORl煪`、`[/BEHAVIORH좾` |
| `frame` | 7 | 2,3 | int/str | 0 … 1（2 个不同值） |
| `do behavior` | 7 | 2,3 | str/int | 0 … 1（2 个不同值） |
| `equipment magical attack` | 5 | 2,3 | str/float | -15 … 100（2 个不同值） |
| `equipment physical attack` | 5 | 3,2 | str/float | -15 … 100（2 个不同值） |
| `dim` | 5 | 5 | str/int | 1 … 1（1 个不同值） |
| `pull appendage` | 5 | 4 | float/int/str | 1.2 … 2500（9 个不同值） |
| `hp max` | 4 | 2 | str/float | 30 … 100（3 个不同值） |
| `set hp` | 4 | 2 | int/str | 0 … 0（1 个不同值） |
| `equipment physical defense` | 4 | 2 | str/float | -30 … 2000（2 个不同值） |
| `magical attack` | 4 | 2 | str/int/float | 20 … 100（4 个不同值） |
| `summon apc` | 4 | 0 |  | — |
| `hp appendage` | 3 | 4 | int | -100 … 5000（9 个不同值） |
| `cast speed` | 3 | 2 | str/float | 4 … 100（2 个不同值） |
| `default attack info` | 3 | 1 | str | `../Attackinfo/Cast.atk`、`../AttackInfo/Attack1.atk` |
| `change my target` | 3 | 1 | str | `[/BEHAVI榾`、`[/BEHAVI씩9`、`[/BEHAVI7�7` |
| `equipment magical defense` | 3 | 3 | str/float | 2000 … 2000（1 个不同值） |
| `enable` | 3 | 1 | str | `[ON]` |
| `send do behavior` | 3 | 4,2,3 | str/int | 0 … 0（1 个不同值） |
| `which` | 3 | 1 | str | `[ME]` |
| `checkup` | 3 | 0 |  | — |
| `ice appendage` | 2 | 4 | int/str | 80 … 10000（6 个不同值） |
| `say speech with position` | 2 | 4 | int/ref/str | -100 … 120（4 个不同值）<br>例：`只要有分身……` |
| `set damage check` | 2 | 3 | int/str | 1 … 5000（3 个不同值） |
| `attackablearea appendage` | 2 | 6 | int/str | 0 … 1000（6 个不同值） |
| `physical defense` | 2 | 2,3 | str/float | -30 … 100（2 个不同值） |
| `stuck` | 2 | 3 | str/int | 200 … 200（1 个不同值） |
| `sub ani with xyz` | 2 | 11,6 | int/str | -12 … 0（3 个不同值） |
| `end keystroke mode` | 2 | 1 | str | `[/BEHAVIOR`、`[/BEHAVIOR�` |
| `interpolation` | 2 | 0 |  | — |
| `change attackinfo` | 1 | 2 | str | `../AttackInfo/Upper_down.atk`、`[/BEHAVIOR�` |
| `magical back attack critical rate` | 1 | 3 | str/float | 100 … 100（1 个不同值） |
| `change attack info` | 1 | 2 | str | `../AttackInfo/Attack2.atk`、`[/BEHAVIO"l` |
| `curse appendage` | 1 | 5 | int/str | 100 … 50000（4 个不同值） |
| `zoom it` | 1 | 2 | int | 100 … 1500（2 个不同值） |
| `remove layer` | 1 | 1 | int | 0 … 0（1 个不同值） |
| `debuff` | 1 | 0 |  | — |
| `debuff ghost` | 1 | 1 | str | `[/BEHAVIfn�` |
| `set damage box` | 1 | 1 | str | `[ON]` |
| `magical critical hit rate` | 1 | 2 | str/float | 5 … 5（1 个不同值） |
| `physical critical hit rate` | 1 | 2 | str/float | 5 … 5（1 个不同值） |
| `set outline` | 1 | 5 | int | 0 … 255（4 个不同值） |
| `magical defense` | 1 | 2 | str/float | 100 … 100（1 个不同值） |
| `camouflage` | 1 | 3 | int/str | 1 … 2000（2 个不同值） |
| `hit recovery` | 1 | 2 | str/float | 10 … 10（1 个不同值） |
| `all active status resistance` | 1 | 2 | str/float | -10 … -10（1 个不同值） |
| `all element` | 1 | 2 | str/float | -10 … -10（1 个不同值） |
| `change floating height` | 1 | 2 | int/str | 60 … 60（1 个不同值） |
| `index` | 1 | 1 | int | 40002 … 40002（1 个不同值） |
| `particle filename` | 1 | 1 | str | `` |
| `level` | 1 | 1 | int | 30 … 30（1 个不同值） |
| `pos` | 1 | 5 | int/str | 0 … 0（1 个不同值） |
| `shake input` | 1 | 2 | str | `[OFF]`、`` |
| `jump power` | 1 | 2 | str/float | -30 … -30（1 个不同值） |
| `mucu limit control` | 1 | 2 | int/str | 10000 … 10000（1 个不同值） |
| `play sound` | 1 | 1 | str | `AMBOX_RESULT` |
| `reset` | 1 | 1 | str | `[CONTROL]` |

## AI 按键 `.key`（4,307 个文件，19 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `input` | 4,288 | 4,5,0 | str/int | 0 … 4000（55 个不同值） |
| `state check` | 1,165 | 4,5,2 | str/int | 0 … 2500（48 个不同值） |
| `state check2` | 130 | 4,5,6 | str/int | 4 … 2000（19 个不同值） |
| `loop start` | 99 | 1 | int | 3 … 500（13 个不同值） |
| `create passiveobject` | 91 | 0 |  | — |
| `loop end` | 62 | 1,0 | str | `�`、`一�`、`$` |
| `index` | 19 | 1 | int | 8015 … 56436（10 个不同值） |
| `level` | 19 | 1 | int | 0 … 60（3 个不同值） |
| `pos` | 19 | 3 | int | 0 … 600（8 个不同值） |
| `use my basepos` | 19 | 0,2 | str | `[/CREATE`、`PASSIVEOBJE�:`、`PASSIVEOBJECT]�,` |
| `summon apc` | 18 | 0 |  | — |
| `particle filename` | 18 | 1 | str | `key/dummy.ptl`、`key/drop.ptl`、`key/scatterSeed.ptl` |
| `switch` | 14 | 0,8,6 | str/int | 10 … 800（10 个不同值） |
| `use my direction` | 13 | 2,0 | str | `[/CREATE`、`PASSIVEOBJECT�`、`PASSIVEOBJECT:` |
| `percent` | 7 | 1 | int | 10 … 90（3 个不同值） |
| `summon monster` | 5 | 0 |  | — |
| `magic circle` | 1 | 0 |  | — |
| `check state2` | 1 | 4 | str/int | 30 … 200（2 个不同值） |
| `exit` | 1 | 1 | str | `[/switch]蠷` |

## 场景对象 `.obj`（4,151 个文件，56 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `layer` | 4,049 | 1,2 | str | `[normal]`、`[bottom]`、`[closeback]` |
| `pass type` | 3,569 | 1,2 | str/ref | `[pass all]`、`[do not pass]`、`[pass only float type]`<br>例：`可以通过` |
| `name` | 3,381 | 1,2,3 | ref/str/int | 0 … 31（10 个不同值）<br>例：`领主导弹` |
| `floating height` | 3,217 | 1 | int | 0 … 250（12 个不同值） |
| `piercing power` | 2,726 | 1,2 | int/str | -1000 … 100000（18 个不同值） |
| `attack info` | 2,153 | 1,2,3 | str/int | 0 … 9（4 个不同值） |
| `width` | 2,029 | 2 | int | 0 … 1000（119 个不同值） |
| `basic action` | 1,961 | 1,2,3 | str | `�`、`Action/dummy.act`、`Action/Body.act` |
| `basic motion` | 1,699 | 1,2 | str | ``、`../../Common/Animation/FireExplosion.ani`、`Animation/FireExplosion.ani` |
| `int data` | 993 | 10,7,4 | int/str | -2000 … 1e+07（272 个不同值） |
| `team` | 839 | 1,2,3 | int/str | -2 … 8030（9 个不同值） |
| `string data` | 836 | 5,6,2 | str/ref | ``、`WOOD_HIT`、`Tile/LeftDoor.til`<br>例：`谢谢你救了我！ 都怪我家丁卡斯这个淘气鬼……` |
| `object destroy condition` | 643 | 2,3,5 | str/int | 0 … 3e+06（71 个不同值） |
| `etc motion` | 622 | 1,2,3 | str | ``、`[/etc`、`../../Common/Animation/EarthQuake.ani` |
| `hp max` | 570 | 1,3,2 | int/str | 1 … 6e+07（65 个不同值） |
| `hp destroy` | 570 | 1,2,0 | int/str | 0 … 8（4 个不同值） |
| `etc action` | 466 | 1,3,2 | str | `[/etc`、`Action/fall_tile_red.act`、`action�` |
| `destroy particle` | 312 | 1,2,0 | str/int | 1 … 1（1 个不同值） |
| `sound category` | 199 | 4,5,7 | str/int | -2 … 60042（13 个不同值） |
| `layer level` | 188 | 1 | int | -10 … 30（6 个不同值） |
| `homing` | 131 | 0 |  | — |
| `last action` | 74 | 1,2 | str | `Action/Mucus2.act`、`Action/Destroy.act`、`Action/Blackhole_mine_Explosion.act` |
| `etc attack info` | 59 | 1,4,5 | str/float | inf … inf（1 个不同值） |
| `vanish on move collision` | 50 | 1,2 | int/str | 0 … 0（1 个不同值） |
| `add particles` | 31 | 0,2,4 | str | `/*`、`*/` |
| `add object effect` | 28 | 3,5,6 | int/str | -200 … 100（9 个不同值） |
| `is hp by difficulty` | 28 | 1,2 | int/str | 1 … 1（1 个不同值） |
| `hp gage` | 18 | 1 | int | 1 … 1（1 个不同值） |
| `homing use` | 16 | 1 | int | 1 … 1（1 个不同值） |
| `homing follow` | 16 | 1,2 | str/int | 0 … 64610（5 个不同值） |
| `homing velocity` | 16 | 2 | int | -50 … 500（10 个不同值） |
| `homing check gap` | 16 | 1,2 | int/str | 1 … 5000（7 个不同值） |
| `for tournament` | 13 | 1 | int | 1 … 1（1 个不同值） |
| `sync animation rotation` | 12 | 1 | int | 0 … 1（2 个不同值） |
| `max rotation` | 12 | 1,2 | int/str | 0 … 360（5 个不同值） |
| `init rotation` | 10 | 1 | int | 0 … 360（2 个不同值） |
| `diff rotation` | 10 | 1,2 | int/str | 100 … 360（3 个不同值） |
| `create sound` | 9 | 2,1 | str | `P_ICECANNON_SHOT`、`THUNDERC_ATK_1`、`BOMB_02` |
| `homing time` | 8 | 2,3 | str/int | 0 … 50000（4 个不同值） |
| `particle` | 6 | 0 |  | — |
| `piercing tolerance` | 4 | 1 | int | 1 … 100（2 个不同值） |
| `is blocking obj` | 4 | 1 | int | 1 … 1（1 个不同值） |
| `quest type` | 4 | 1,3,2 | str | `[must be destroyed]`、``[must`、`be` |
| `following immortal` | 4 | 1 | str | `Z�`、`��`、`�` |
| `die when parent die` | 4 | 1 | int | 1 … 1（1 个不同值） |
| `trap` | 3 | 1 | int | 1 … 1（1 个不同值） |
| `under gravity` | 3 | 1 | int | 1 … 1（1 个不同值） |
| `transparent on meet player` | 3 | 1,3 | int/str | 0 … 1（2 个不同值） |
| `pvp room transparent value for observer` | 3 | 1,3 | int/str | 0 … 255（3 个不同值） |
| `category` | 3 | 1 | str | `[machine]`、`[undead]` |
| `can beat index` | 3 | 1 | int | 61235 … 61235（1 个不同值） |
| `apply physics` | 2 | 1 | int | 1500 … 1500（1 个不同值） |
| `independent drop` | 1 | 28 | int | 0 … 1e+06（6 个不同值） |
| `list` | 1 | 4 | int | 1 … 2.74904e+06（3 个不同值） |
| `for school` | 1 | 1 | int | 1 … 1（1 个不同值） |
| `passive object` | 1 | 54 | str/int | 170 … 5.70002e+07（6 个不同值） |

## AI 脚本 `.ai` / `.aic`（4,376 个文件，54 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `ai pattern` | 4,366 | 0,4,2 | str/int/float | -1 … 500（16 个不同值） |
| `return` | 1,444 | 1,3,4 | int/str/float | -1 … 100（22 个不同值） |
| `think` | 1,196 | 6,3,4 | str/float/int | -300 … 240000（163 个不同值） |
| `true` | 1,188 | 0,2,4 | str/int/float | -1 … 150（21 个不同值） |
| `false` | 1,183 | 0,2,4 | str/int/float | -1 … 60（23 个不同值） |
| `quick skill` | 370 | 12,10,8 | int | 0 … 190（104 个不同值） |
| `minimum info` | 369 | 16,18 | int/str/ref | 0 … 90（57 个不同值）<br>例：`幽灵` |
| `additional character status` | 369 | 37,36 | int/float | -6000 … 500000（46 个不同值） |
| `think term` | 369 | 1 | int | 100 … 1000（10 个不同值） |
| `destination change term` | 369 | 1 | int | 50 … 1000（12 个不同值） |
| `warlike` | 369 | 1 | int | -70 … 100（13 个不同值） |
| `vision` | 369 | 1 | int | 250 … 1700（13 个不同值） |
| `targeting bonus` | 369 | 28,26,27 | int/str | -100 … 200（18 个不同值） |
| `key stream` | 369 | 10,14,12 | str | ``、`a.key`、`s.key` |
| `skill` | 368 | 28,38,26 | int | 0 … 217（139 个不同值） |
| `quick item` | 366 | 0,2,4 | int | 1 … 2.60026e+06（107 个不同值） |
| `equipment` | 366 | 54,51,45 | int | -1 … 2.03001e+06（2,015 个不同值） |
| `keep distance with target` | 360 | 1 | int | 0 … 500（23 个不同值） |
| `character status rate` | 340 | 41,37,40 | int/float | 0 … 10000（88 个不同值） |
| `speech on situation` | 335 | 0,3 | str | `[/speech`、`on`、`situation�` |
| `attack damage rate` | 285 | 1 | float/int | 0.01 … 5（51 个不同值） |
| `appearance point` | 274 | 1 | int | 0 … 500（8 个不同值） |
| `skill correction` | 236 | 0,2,4 | int/float | 0 … 1000（108 个不同值） |
| `pvp win point` | 235 | 2 | int | 0 … 4（5 个不同值） |
| `add equipment status from level` | 206 | 1,3 | int/str | 1 … 1（1 个不同值） |
| `import ai` | 170 | 1,3 | str | `fight.ai`、`100.ai`、`buff.ai` |
| `armor subtype` | 162 | 1 | int/str | 2 … 4（3 个不同值） |
| `far attack reaction rate` | 156 | 1 | int | 30 … 100（7 个不同值） |
| `custom skill level` | 146 | 0,52,40 | int | 1 … 70（30 个不同值） |
| `return str` | 128 | 1 | str | `x`、`rose`、`catch` |
| `death tower item` | 126 | 0,2,4 | int | 5000 … 10000（11 个不同值） |
| `independent drop` | 99 | 14,16,28 | int/str | 0 … 1e+06（78 个不同值） |
| `on attack` | 80 | 3,6,7 | int/ref/str | 0 … 100（21 个不同值）<br>例：`呜啊！` |
| `limit passiveobject` | 73 | 0,3,4 | int | 20001 … 23017（16 个不同值） |
| `key cooltime` | 64 | 4,2,0 | str/int | 500 … 3e+07（17 个不同值） |
| `on damage` | 45 | 2,5,6 | ref/int/str | 5 … 100（7 个不同值）<br>例：`你们想干什么？` |
| `keep range distance with target` | 40 | 4 | int | 0 … 650（19 个不同值） |
| `on appear` | 34 | 2,5 | ref/int/str | 20 … 100（6 个不同值）<br>例：`我什么都不记得了……` |
| `party member` | 34 | 4,2,0 | int | 0 … 10901（5 个不同值） |
| `on die` | 29 | 2,5 | ref/int/str | 0 … 100（6 个不同值）<br>例：`请守护塞利提……` |
| `rarity` | 20 | 1 | str | `rare`、`common`、`epic` |
| `on stand` | 10 | 2,5 | ref/int/str | 5 … 100（3 个不同值）<br>例：`我不是人妖！` |
| `summon monster status rate` | 9 | 2 | int/float | 0.06 … 35（7 个不同值） |
| `drop avatar item` | 6 | 26,29,35 | int/float | 1 … 1.67004e+06（50 个不同值） |
| `on disappear` | 4 | 2,3 | ref/int/str | 50 … 100（2 个不同值）<br>例：`啊？躲哪儿去了？` |
| `character status rate special` | 4 | 41 | int/float | 0.3 … 1500（18 个不同值） |
| `attack damage rate special` | 4 | 1 | float/int | 1.1 … 3.1（4 个不同值） |
| `doll special dungeon` | 4 | 1 | int | 33 … 1502（4 个不同值） |
| `leave body` | 2 | 1 | int | 0 … 0（1 个不同值） |
| `on key` | 2 | 6,3 | int/str/ref | 0 … 50（4 个不同值）<br>例：`呃呃呃……啊……！！` |
| `default equipment` | 2 | 1 | int | 0 … 0（1 个不同值） |
| `intelligence` | 2 | 3 | int | 50 … 3000（4 个不同值） |
| `skill data up` | 1 | 7 | str/int | 0 … 72（3 个不同值） |
| `retrun` | 1 | 1 | int | -1 … -1（1 个不同值） |

## 图块 `.til`（3,316 个文件，3 个字段）

| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |
|---|---|---|---|---|
| `image` | 3,316 | 2 | str/int | 0 … 32（33 个不同值） |
| `pass type` | 3,316 | 140,420,141 | int/str/float | 0 … 47（12 个不同值） |
| `tile type` | 2,017 | 1 | str | `[extended]`、`[basic]` |
