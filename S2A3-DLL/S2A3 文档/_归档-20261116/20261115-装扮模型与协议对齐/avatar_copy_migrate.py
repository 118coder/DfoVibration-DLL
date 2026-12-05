#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""avatar_copy_migrate.py —— 装扮「拥有 + 穿戴」双份模型的一次性 DB 迁移。

背景（两轮实测定案，见 _tmp/avatar-copy.md）：
  * 外观需要「拥有 + 穿戴」两份同时存在：
      - 拥有：inventory.avatar（装扮容器 1），noti13 listType=1 下发；
      - 穿戴：inventory.equipslot 的 0..8 槽（容器 3），noti2 装备段下发。
  * 模型 A（只有 equipslot 0-8）→ 身上没有任何装扮外观；
  * 模型 B（只有容器 1 的 0-8）→ 装扮页当“拥有”列出、穿上不换外观。

本脚本只做一次幂等迁移（默认角色 24 = test01）：
  1) avatar[0..8] = 规范 9 件（按槽 0..8，缺的槽从容器 1 其它槽找同 itemId 的记录补，
     找不到时用模板兜底构造 item_type=8 记录）；
  2) equipslot[0..8] = 同一批 9 件的**克隆**（61 字节逐字段复制）；
  3) 其它一律不动：equipslot[9]/[11..18]、背包、金币、cargo、avatar[21] 等非 0-8 槽、
     其它角色行、charac_inven_expand 全列。
迁移只 UPDATE inventory 的 avatar / equipslot 两列，不经过 ItemStore.save()，
所以其它容器在字节层面不会被重写。

用法（服务端/客户端必须先停）：
  python tools\\avatar_copy_migrate.py --dry                  # 只看差异，不写库
  python tools\\avatar_copy_migrate.py --dump-pre             # 只导出回退快照（含差异预览）
  python tools\\avatar_copy_migrate.py --apply                # 迁移（自动先建 .bak 再写）
  python tools\\avatar_copy_migrate.py --apply --dump-pre     # 迁移 + 同时导出回退快照
  python tools\\avatar_copy_migrate.py --restore _tmp\\avatar-copy-pre.json   # 精确回退两列

回退方式（任选其一）：
  a) python tools\\avatar_copy_migrate.py --restore _tmp\\avatar-copy-pre.json
  b) 停服后把脚本自动生成/任务里给的 items.db.bak-* 复制回 items.db（删掉 -wal/-shm）

退出码：0 成功（含 dry/dump）；1 校验失败或参数/环境错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRV_DIR = os.path.dirname(HERE)
if SRV_DIR not in sys.path:
    sys.path.insert(0, SRV_DIR)

from dnf.items import (  # noqa: E402  (需要先把服务端根目录塞进 sys.path)
    AVATAR_SLOTS as AVATAR_SLOTS_COUNT,
    EQUIPSLOT_SLOTS,
    ITEM_BYTES,
    TYPE_AVATAR,
    ItemArray,
    InvenItem,
)

# 规范 9 件：槽 0..8（0=帽 1=发 2=脸 3=衣 4=裤 5=鞋 6=胸 7=腰 8=肤）
CANONICAL_AVATAR_IDS = (
    2684078,   # 0
    39400,     # 1
    39800,     # 2
    2684603,   # 3
    41000,     # 4
    41800,     # 5
    40200,     # 6
    2684857,   # 7
    42200,     # 8
)
WEAR_SLOTS = len(CANONICAL_AVATAR_IDS)          # 9
DEFAULT_CHARAC_NO = 24                          # test01
DEFAULT_DUMP_PATH = os.path.join(SRV_DIR, '_tmp', 'avatar-copy-pre.json')

DB_PATH = os.path.join(SRV_DIR, 'items.db')


# --------------------------------------------------------------------------- #
# 小工具
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data or b'').hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def slot_hex(item) -> str:
    """一条 61 字节记录的 hex（空槽返回 61×'00'，便于逐槽比较）。"""
    raw = bytearray(ITEM_BYTES)
    if item is not None and not item.is_empty():
        item.write(raw, 0)
    return bytes(raw).hex()


def slot_id(item) -> int:
    if item is None or item.is_empty():
        return 0
    return int(item.item_id)


def fmt_item(item) -> str:
    if item is None or item.is_empty():
        return '(空)'
    return '%d/type%d' % (int(item.item_id), int(item.item_type))


def item_fields(item) -> str:
    """一份便于人眼核对的字段摘要（itemId/强化/附魔/耐久/增幅）。"""
    if item is None or item.is_empty():
        return '(空)'
    return ('id=%d type=%d attr=0x%02X(强化%d) add=%d dur=%d enchant=%d '
            'amp=%d/%d seal=%d' % (
                int(item.item_id), int(item.item_type), int(item.item_attr),
                int(item.upgrade()), int(item.add_info), int(item.endurance),
                int(item.enchant), int(item.amp_type), int(item.amp_value),
                1 if item.attach_type else 0))


# --------------------------------------------------------------------------- #
# 读库（直接 sqlite3，不走 ItemStore —— 避免 normalize_home_slots 之类的读档副作用）
# --------------------------------------------------------------------------- #
def open_db(path: str) -> sqlite3.Connection:
    if not os.path.exists(path):
        raise SystemExit('items.db 不存在：%s' % path)
    conn = sqlite3.connect(path, timeout=30)
    conn.execute('PRAGMA busy_timeout=30000')
    return conn


def table_columns(conn: sqlite3.Connection, table: str) -> list:
    return [row[1] for row in conn.execute('PRAGMA table_info(%s)' % table)]


def read_row(conn: sqlite3.Connection, charac_no: int) -> dict:
    cols = table_columns(conn, 'inventory')
    wanted = ['money', 'coin', 'pay_coin', 'event_coin', 'inventory_capacity',
              'inventory', 'equipslot', 'creature']
    if 'avatar' not in cols:
        raise SystemExit('inventory 表没有 avatar 列，先启动一次新服务端建列再迁')
    wanted.append('avatar')
    row = conn.execute(
        'SELECT %s FROM inventory WHERE charac_no = ?' % ', '.join(wanted),
        (int(charac_no),)).fetchone()
    if row is None:
        raise SystemExit('inventory 表里没有角色 %d 的行' % int(charac_no))
    data = dict(zip(wanted, row))
    expand = conn.execute(
        'SELECT cargo, cargo_capacity FROM charac_inven_expand WHERE charac_no = ?',
        (int(charac_no),)).fetchone()
    data['cargo'], data['cargo_capacity'] = (expand if expand else (b'', 0))
    data['charac_no'] = int(charac_no)
    return data


def snapshot_all_rows(conn: sqlite3.Connection) -> dict:
    """所有角色行的列级快照（用于证明「只动了目标角色的两列」）。"""
    inv_cols = table_columns(conn, 'inventory')
    exp_cols = table_columns(conn, 'charac_inven_expand')
    snap = {}
    for table, cols in (('inventory', inv_cols), ('charac_inven_expand', exp_cols)):
        q = 'SELECT charac_no, %s FROM %s ORDER BY charac_no' % (
            ', '.join(c for c in cols if c != 'charac_no'), table)
        for row in conn.execute(q):
            cno = int(row[0])
            snap['%s:%d' % (table, cno)] = tuple(
                sha256_bytes(v if isinstance(v, (bytes, bytearray)) else str(v).encode())
                for v in row[1:])
    return snap


def state_of(data: dict) -> dict:
    return {
        'avatar': ItemArray.decode(data.get('avatar'), AVATAR_SLOTS_COUNT),
        'equipslot': ItemArray.decode(data.get('equipslot'), EQUIPSLOT_SLOTS),
        'inventory': ItemArray.decode(data.get('inventory'), 249),
        'creature': ItemArray.decode(data.get('creature'), 242),
        'cargo': ItemArray.decode(data.get('cargo'), 152),
    }


# --------------------------------------------------------------------------- #
# 目标状态
# --------------------------------------------------------------------------- #
def find_source(avatar: ItemArray, item_id: int, prefer_slot: int):
    """给规范 itemId 找一条可克隆的源记录：先本槽、再容器 1 其它槽。"""
    cur = avatar.get(prefer_slot)
    if cur is not None and not cur.is_empty() and int(cur.item_id) == int(item_id):
        return cur, prefer_slot
    for slot in range(avatar.slots):
        it = avatar.get(slot)
        if it is not None and not it.is_empty() and int(it.item_id) == int(item_id):
            return it, slot
    return None, -1


def build_targets(state: dict) -> tuple:
    """返回 (new_avatar, new_equipslot, rows)，rows 是供打印的前后对照。"""
    avatar = state['avatar']
    equipslot = state['equipslot']
    new_avatar = ItemArray.empty(AVATAR_SLOTS_COUNT)
    for slot in range(AVATAR_SLOTS_COUNT):
        new_avatar.set(slot, avatar.get(slot).clone() if avatar.get(slot) is not None
                       else InvenItem())

    rows = []
    for slot, item_id in enumerate(CANONICAL_AVATAR_IDS):
        before = avatar.get(slot)
        source, source_slot = find_source(avatar, item_id, slot)
        if source is None:
            warn = '容器 1 里找不到 itemId=%d，用模板兜底构造' % item_id
            target = InvenItem(item_id=item_id, item_type=TYPE_AVATAR, add_info=0)
            source_slot = -1
        else:
            warn = ''
            if (before is not None and not before.is_empty()
                    and int(before.item_id) == int(item_id)):
                target = before.clone()      # 本槽已经是目标件：保留原记录（幂等）
            else:
                target = source.clone()      # 从容器 1 其它槽克隆过来的记录
        new_avatar.set(slot, target)
        rows.append({'slot': slot, 'item_id': item_id,
                     'before': fmt_item(before), 'after': fmt_item(target),
                     'source_slot': source_slot, 'warn': warn})

    new_equipslot = ItemArray.empty(EQUIPSLOT_SLOTS)
    for slot in range(EQUIPSLOT_SLOTS):
        cur = equipslot.get(slot)
        if slot < WEAR_SLOTS:
            new_equipslot.set(slot, new_avatar.get(slot).clone())
        else:
            new_equipslot.set(slot, cur.clone() if cur is not None else InvenItem())

    wear_rows = []
    for slot in range(EQUIPSLOT_SLOTS):
        before = equipslot.get(slot)
        after = new_equipslot.get(slot)
        if slot < WEAR_SLOTS or slot_id(before) != slot_id(after):
            wear_rows.append({'slot': slot, 'before': fmt_item(before),
                              'after': fmt_item(after),
                              'changed': slot_hex(before) != slot_hex(after)})
    return new_avatar, new_equipslot, rows, wear_rows


def blob_of(array: ItemArray) -> bytes:
    return array.encode()


# --------------------------------------------------------------------------- #
# 打印
# --------------------------------------------------------------------------- #
def print_header(charac_no: int, data: dict) -> None:
    print('=' * 78)
    print('装扮「拥有 + 穿戴」双份迁移 · 角色 %d · %s' % (
        charac_no, time.strftime('%Y-%m-%d %H:%M:%S')))
    print('DB: %s' % DB_PATH)
    print('金币=%d 点券/代币(合并)=%d pay_coin=%d event_coin=%d cargo_capacity=%d' % (
        int(data.get('money') or 0), int(data.get('coin') or 0),
        int(data.get('pay_coin') or 0), int(data.get('event_coin') or 0),
        int(data.get('cargo_capacity') or 0)))
    print('=' * 78)


def print_preview(data: dict, rows: list, wear_rows: list) -> None:
    print('\n[1] avatar（装扮容器 1）0..8 = 规范 9 件')
    print('  slot  before                after                 source')
    for row in rows:
        source = '本槽' if row['source_slot'] == row['slot'] else (
            '容器1[%d]' % row['source_slot'] if row['source_slot'] >= 0 else '模板兜底')
        print('  %-5d %-20s %-20s %s' % (
            row['slot'], row['before'], row['after'], source))
        if row['warn']:
            print('        WARN: %s' % row['warn'])

    print('\n[2] equipslot（容器 3）0..8 = 上述 9 件的逐字段克隆（9..18 装备不动）')
    print('  slot  before                after                 changed')
    for row in wear_rows:
        print('  %-5d %-20s %-20s %s' % (
            row['slot'], row['before'], row['after'],
            'YES' if row['changed'] else 'no'))

    print('\n[3] 非 0-8 的 avatar / equipslot 槽（必须一行不动）')
    av = state_of(data)['avatar']
    eq = state_of(data)['equipslot']
    extra = [(s, slot_id(av.get(s))) for s in range(AVATAR_SLOTS_COUNT) if s >= WEAR_SLOTS
             and av.get(s) is not None and not av.get(s).is_empty()]
    print('  avatar[9..39] 非空: %s' % (
        ', '.join('%d:%d' % (s, i) for s, i in extra) or '(全空)'))
    eq_extra = [(s, fmt_item(eq.get(s))) for s in range(WEAR_SLOTS, EQUIPSLOT_SLOTS)]
    print('  equipslot[9..22]: %s' % ', '.join('%d:%s' % (s, t) for s, t in eq_extra))


def print_verify_result(data, state, new_avatar, new_equipslot, charac_no) -> None:
    print('\n[4] 校验')
    ok = True
    for slot, item_id in enumerate(CANONICAL_AVATAR_IDS):
        av = new_avatar.get(slot)
        eq = new_equipslot.get(slot)
        good = (slot_id(av) == int(item_id) and slot_id(eq) == int(item_id)
                and slot_hex(av) == slot_hex(eq))
        ok &= good
        print('  avatar[%d]=%d equipslot[%d]=%d 两份61字节一致=%s' % (
            slot, slot_id(av), slot, slot_id(eq), 'YES' if good else 'NO'))
    # 其它槽逐槽未变
    for name in ('avatar', 'equipslot', 'inventory', 'creature', 'cargo'):
        before = state[name]
        after = {'avatar': new_avatar, 'equipslot': new_equipslot,
                 'inventory': state['inventory'], 'creature': state['creature'],
                 'cargo': state['cargo']}[name]
        changed = [s for s in range(before.slots)
                   if slot_hex(before.get(s)) != slot_hex(after.get(s))]
        print('  %-10s 变动槽: %s' % (name, changed or '无'))
        if name in ('avatar', 'equipslot'):
            bad = [s for s in changed if s >= WEAR_SLOTS]
            if bad:
                ok = False
                print('    ERROR: 非 0-8 槽被改动了：%s' % bad)
        elif changed:
            ok = False
            print('    ERROR: 其它容器不应变动：%s' % changed)
    if not ok:
        raise SystemExit('校验失败：迁移结果不符合预期')
    print('  校验通过 [OK]')


# --------------------------------------------------------------------------- #
# dump / restore / apply
# --------------------------------------------------------------------------- #
def dump_pre(path: str, conn: sqlite3.Connection, charac_no: int,
             data: dict, force: bool = False) -> None:
    if os.path.exists(path) and not force:
        raise SystemExit('回退快照已存在：%s（要覆盖请加 --force）' % path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    avatar = ItemArray.decode(data.get('avatar'), AVATAR_SLOTS_COUNT)
    equipslot = ItemArray.decode(data.get('equipslot'), EQUIPSLOT_SLOTS)
    payload = {
        'version': 1,
        'created_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'db': DB_PATH,
        'db_sha256': sha256_file(DB_PATH),
        'charac_no': int(charac_no),
        'avatar_slots': AVATAR_SLOTS_COUNT,
        'equipslot_slots': EQUIPSLOT_SLOTS,
        'avatar_blob_hex': bytes(data.get('avatar') or b'').hex(),
        'equipslot_blob_hex': bytes(data.get('equipslot') or b'').hex(),
        'avatar_slot_hex': {str(s): slot_hex(avatar.get(s))
                            for s in range(AVATAR_SLOTS_COUNT)},
        'equipslot_slot_hex': {str(s): slot_hex(equipslot.get(s))
                               for s in range(EQUIPSLOT_SLOTS)},
        'other_columns': {
            'money': int(data.get('money') or 0),
            'coin': int(data.get('coin') or 0),
            'pay_coin': int(data.get('pay_coin') or 0),
            'event_coin': int(data.get('event_coin') or 0),
            'inventory_sha256': sha256_bytes(bytes(data.get('inventory') or b'')),
            'creature_sha256': sha256_bytes(bytes(data.get('creature') or b'')),
            'cargo_sha256': sha256_bytes(bytes(data.get('cargo') or b'')),
            'cargo_capacity': int(data.get('cargo_capacity') or 0),
        },
    }
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('\n[5] 回退快照已写入：%s' % path)


def checkpoint(conn: sqlite3.Connection) -> tuple:
    row = conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    return tuple(row) if row else (0, 0, 0)


def restore_from(path: str, conn: sqlite3.Connection, charac_no: int) -> None:
    with open(path, encoding='utf-8') as fh:
        payload = json.load(fh)
    if int(payload.get('charac_no', -1)) != int(charac_no):
        raise SystemExit('快照角色 %s 与 --charac-no=%d 不一致' % (
            payload.get('charac_no'), charac_no))
    avatar_blob = bytes.fromhex(payload['avatar_blob_hex']) if payload.get(
        'avatar_blob_hex') else b''
    equipslot_blob = bytes.fromhex(payload['equipslot_blob_hex']) if payload.get(
        'equipslot_blob_hex') else b''
    # 先校验快照本身没被截断（长度必须能解码）
    ItemArray.decode(avatar_blob, AVATAR_SLOTS_COUNT)
    ItemArray.decode(equipslot_blob, EQUIPSLOT_SLOTS)
    conn.execute('BEGIN IMMEDIATE')
    try:
        cur = conn.execute(
            'UPDATE inventory SET avatar = ?, equipslot = ? WHERE charac_no = ?',
            (avatar_blob, equipslot_blob, int(charac_no)))
        if cur.rowcount != 1:
            conn.rollback()
            raise SystemExit('回退失败：UPDATE 影响行数 %d' % cur.rowcount)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    checkpoint(conn)
    # 读回校验：两列必须与快照**逐字节**一致
    row = conn.execute(
        'SELECT avatar, equipslot FROM inventory WHERE charac_no = ?',
        (int(charac_no),)).fetchone()
    if row is None or bytes(row[0] or b'') != avatar_blob \
            or bytes(row[1] or b'') != equipslot_blob:
        raise SystemExit('回退校验失败：读回的两列与快照不一致')
    print('已回退角色 %d 的 avatar / equipslot 两列（快照 %s）' % (charac_no, path))
    print('读回逐字节一致 [OK]')
    print('new items.db sha256 = %s' % sha256_file(DB_PATH))


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    global DB_PATH
    ap = argparse.ArgumentParser(
        description='装扮「拥有 + 穿戴」双份迁移（avatar[0..8] + equipslot[0..8] 克隆）')
    ap.add_argument('--db', default=DB_PATH, help='items.db 路径（默认 %(default)s）')
    ap.add_argument('--charac-no', type=int, default=DEFAULT_CHARAC_NO,
                    help='角色 id（默认 %(default)s = test01）')
    ap.add_argument('--dry', action='store_true', help='只看差异，不写库（默认行为）')
    ap.add_argument('--dump-pre', action='store_true',
                    help='导出回退快照（可与 --dry/--apply 组合）')
    ap.add_argument('--dump-path', default=DEFAULT_DUMP_PATH,
                    help='回退快照路径（默认 _tmp/avatar-copy-pre.json）')
    ap.add_argument('--force', action='store_true', help='允许覆盖已存在的快照文件')
    ap.add_argument('--apply', action='store_true', help='真正写库')
    ap.add_argument('--restore', default=None, metavar='JSON',
                    help='从回退快照精确恢复 avatar / equipslot 两列后退出')
    ap.add_argument('--no-backup', action='store_true',
                    help='--apply 时不自动生成 items.db.bak-avatar-copy-<时间> 备份')
    args = ap.parse_args(argv)

    DB_PATH = os.path.abspath(args.db)
    if not os.path.exists(DB_PATH):
        raise SystemExit('items.db 不存在：%s' % DB_PATH)

    # --dry / --dump-pre 读的是「临时副本（items.db + -wal + -shm）」：SQLite 在最后
    # 一个连接关闭时会自动 checkpoint WAL，直接开真库会顺手改 items.db 的字节。
    # --apply / --restore 才直接开真库（checkpoint 本来就是写入流程的一部分）。
    work_db = DB_PATH
    work_dir = None
    if not args.apply and not args.restore:
        work_dir = tempfile.mkdtemp(prefix='avatar-copy-dry-')
        work_db = os.path.join(work_dir, 'items.db')
        shutil.copy2(DB_PATH, work_db)
        for suffix in ('-wal', '-shm'):
            if os.path.exists(DB_PATH + suffix):
                shutil.copy2(DB_PATH + suffix, work_db + suffix)

    conn = open_db(work_db)
    try:
        if args.restore:
            restore_from(args.restore, conn, args.charac_no)
            return 0

        data = read_row(conn, args.charac_no)
        state = state_of(data)
        print_header(args.charac_no, data)
        print('当前 items.db 主文件 sha256 = %s' % sha256_file(DB_PATH))
        print('（%s）' % ('读临时副本，含 -wal 未合并部分' if work_dir else '直接读写真库'))

        new_avatar, new_equipslot, rows, wear_rows = build_targets(state)
        print_preview(data, rows, wear_rows)
        print_verify_result(data, state, new_avatar, new_equipslot, args.charac_no)

        avatar_before = bytes(data.get('avatar') or b'')
        equipslot_before = bytes(data.get('equipslot') or b'')
        avatar_after = blob_of(new_avatar)
        equipslot_after = blob_of(new_equipslot)
        changed = (avatar_after != avatar_before) or (equipslot_after != equipslot_before)
        print('\n[5] 写库计划')
        print('  avatar     blob: %d -> %d 字节，sha256 %s -> %s' % (
            len(avatar_before), len(avatar_after),
            sha256_bytes(avatar_before)[:16], sha256_bytes(avatar_after)[:16]))
        print('  equipslot  blob: %d -> %d 字节，sha256 %s -> %s' % (
            len(equipslot_before), len(equipslot_after),
            sha256_bytes(equipslot_before)[:16], sha256_bytes(equipslot_after)[:16]))
        if not changed:
            print('  已经是目标状态（幂等）：不写库')

        if args.dump_pre:
            dump_pre(args.dump_path, conn, args.charac_no, data, force=args.force)

        if not args.apply:
            print('\nDRY-RUN：未写库。确认无误后加 --apply 执行。')
            return 0

        if not changed:
            print('不需要迁移（幂等），退出。')
            return 0

        # 先把当前 WAL 并回主库，让「迁移前」有一个完整的文件级备份点
        cp = checkpoint(conn)
        before_sha = sha256_file(DB_PATH)
        print('\n[6] 写库前 WAL checkpoint=%s，items.db sha256(前) = %s' % (
            cp, before_sha))

        # 记录所有行/列指纹，写完后证明只动了目标角色的两列
        rows_before = snapshot_all_rows(conn)

        backup_path = None
        if not args.no_backup:
            backup_path = '%s.bak-avatar-copy-%s' % (DB_PATH, time.strftime('%Y%m%d-%H%M%S'))
            shutil.copy2(DB_PATH, backup_path)
            print('  已备份迁移前 DB：%s' % backup_path)

        conn.execute('BEGIN IMMEDIATE')
        try:
            cur = conn.execute(
                'UPDATE inventory SET avatar = ?, equipslot = ? WHERE charac_no = ?',
                (avatar_after, equipslot_after, int(args.charac_no)))
            if cur.rowcount != 1:
                conn.rollback()
                raise SystemExit('写库失败：UPDATE 影响行数 %d' % cur.rowcount)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

        cp_after = checkpoint(conn)
        after_sha = sha256_file(DB_PATH)
        print('  写库后 WAL checkpoint=%s' % (cp_after,))
        print('\n[7] 读回校验（重新 SELECT，不信任内存副本）')
        data2 = read_row(conn, args.charac_no)
        state2 = state_of(data2)
        for slot, item_id in enumerate(CANONICAL_AVATAR_IDS):
            av = state2['avatar'].get(slot)
            eq = state2['equipslot'].get(slot)
            good = (slot_id(av) == int(item_id) and slot_id(eq) == int(item_id)
                    and slot_hex(av) == slot_hex(eq))
            print('  avatar[%d]=%d equipslot[%d]=%d 两份61字节一致=%s %s' % (
                slot, slot_id(av), slot, slot_id(eq),
                'YES' if good else 'NO', '' if good else '<<< ERROR'))
            if not good:
                raise SystemExit('读回校验失败：槽 %d' % slot)
        # 其它槽 / 其它容器 / 其它角色逐槽逐列未变
        for name in ('avatar', 'equipslot'):
            bad = [s for s in range(getattr(state2[name], 'slots'))
                   if s >= WEAR_SLOTS
                   and slot_hex(state2[name].get(s)) != slot_hex(state[name].get(s))]
            if bad:
                raise SystemExit('%s 非 0-8 槽被改动：%s' % (name, bad))
        for name in ('inventory', 'creature', 'cargo'):
            bad = [s for s in range(state2[name].slots)
                   if slot_hex(state2[name].get(s)) != slot_hex(state[name].get(s))]
            if bad:
                raise SystemExit('%s 容器被改动：%s' % (name, bad))
        for key in ('money', 'coin', 'pay_coin', 'event_coin', 'cargo_capacity'):
            if int(data2.get(key) or 0) != int(data.get(key) or 0):
                raise SystemExit('列 %s 被改动' % key)
        rows_after = snapshot_all_rows(conn)
        changed_rows = sorted(k for k in set(rows_before) | set(rows_after)
                              if rows_before.get(k) != rows_after.get(k))
        expect = {'inventory:%d' % int(args.charac_no)}
        if [k for k in changed_rows if k not in expect]:
            raise SystemExit('除目标角色外还有行被改动：%s' %
                             [k for k in changed_rows if k not in expect])
        print('  其它容器 / 其它角色 / 货币列：逐槽逐列未变 [OK]')

        print('\n[8] 完成')
        print('  items.db sha256(前) = %s' % before_sha)
        print('  items.db sha256(后) = %s' % after_sha)
        print('  items.db-wal 大小 = %d 字节（checkpoint 后应为 0/不存在）' % (
            os.path.getsize(DB_PATH + '-wal') if os.path.exists(DB_PATH + '-wal') else 0))
        if backup_path:
            print('  迁移前整库备份：%s' % backup_path)
        if args.dump_pre:
            print('  两列回退快照：%s' % args.dump_path)
        print('  回退方式：')
        print('    a) python tools\\avatar_copy_migrate.py --restore %s'
              % (args.dump_path if args.dump_pre else '<先 --dump-pre 生成的 json>'))
        if backup_path:
            print('    b) 停服后 copy "%s" items.db（并删掉 items.db-wal/-shm）'
                  % backup_path)
        print('\n汇报用：新 items.db sha256 前 12 位 = %s' % after_sha[:12])
        return 0
    finally:
        conn.close()
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
