/* vib_watch.exe <秒数> —— 实时监听共享内存环, 打印 DLL 发出的每个事件
 * 用途: 真机判断"DLL 到底有没有发事件"。
 *   有事件 -> DLL 没问题, 不震就是宿主侧(路线/参数/输出)
 *   没事件 -> 钩子没被触发, 问题在钩子本身
 * 纯只读: 只推进自己的读位置, 不改 head/tail/seq。 */
#include <windows.h>
#include <stdio.h>

#define RING_SIZE 262144

typedef struct { DWORD type, strength, tick, reserved; } Ev;

typedef struct {
    volatile DWORD head, tail;
    DWORD capacity;
    BYTE data[RING_SIZE];
} Ring;

typedef struct {
    DWORD magic, version, gamePid, flags;
    volatile DWORD seq, lastTick;
    DWORD apiVersion[7];
    Ring ring;
} Shm;

static const char *name(DWORD t)
{
    switch (t) {
    case 0:  return "ATTACK";
    case 1:  return "DAMAGE";
    case 2:  return "TARGET_DIE";
    case 3:  return "RESET_COMBO";
    case 4:  return "START_BATTLE";
    case 5:  return "ACTION_END";
    case 6:  return "SHAKE_INPUT";
    case 7:  return "HP_LOST";
    case 8:  return "RATING";
    case 9:  return "COMBO";
    case 10: return "FONT";
    case 11: return "RANKING";
    case 12: return "KILLPOINT";
    case 13: return "DODGE";
    case 14: return "CRIT";
    case 15: return "BREAK";
    case 16: return "BACK";
    case 17: return "FINAL_KILL";
    case 18: return "AERIAL";
    case 19: return "ARMOR_BREAK";
    case 20: return "BUFF_STACK";
    case 21: return "KILL";
    case 22: return "SHAKE_SCREEN";
    case 23: return "MOVE";
    case 24: return "SKILL_HIT";
    case 25: return "CRIT_SHAKE";
    default: return "?";
    }
}

int main(int argc, char **argv)
{
    HANDLE map;
    Shm *shm;
    DWORD start, pos, secs = 60, i;
    int counts[32] = {0};
    int total = 0;

    if (argc > 1) secs = (DWORD)atoi(argv[1]);

    map = OpenFileMappingA(FILE_MAP_READ, FALSE, "Local\\DfoVibrationShm");
    if (!map) { printf("打不开共享内存 %lu —— DLL 没注入?\n", GetLastError()); return 1; }
    shm = (Shm *)MapViewOfFile(map, FILE_MAP_READ, 0, 0, sizeof(Shm));
    if (!shm) { printf("映射失败 %lu\n", GetLastError()); return 1; }

    printf("已附着: magic=%08lX pid=%lu flags=%lu seq=%lu\n",
           (unsigned long)shm->magic, (unsigned long)shm->gamePid,
           (unsigned long)shm->flags, (unsigned long)shm->seq);
    printf("开始监听 %lu 秒 (只读)...\n", (unsigned long)secs);
    fflush(stdout);

    pos = shm->ring.tail;
    start = GetTickCount();
    while (GetTickCount() - start < secs * 1000) {
        DWORD head = shm->ring.head;
        while ((DWORD)(head - pos) >= sizeof(Ev)) {
            Ev ev;
            DWORD p = pos % shm->ring.capacity;
            memcpy(&ev, shm->ring.data + p, sizeof(ev));
            printf("  [%6lu] %-12s str=%3lu cnt=%lu\n", (unsigned long)ev.tick,
                   name(ev.type), (unsigned long)ev.strength, (unsigned long)ev.reserved);
            fflush(stdout);
            if (ev.type < 32) counts[ev.type]++;
            total++;
            pos += sizeof(ev);
        }
        Sleep(20);
    }

    printf("--- 共 %d 个事件 ---\n", total);
    for (i = 0; i < 32; i++)
        if (counts[i]) printf("  %-12s x%d\n", name(i), counts[i]);
    if (!total) printf("  (一个事件都没收到: 钩子没被触发, 或还没进图)\n");
    UnmapViewOfFile(shm);
    CloseHandle(map);
    return total ? 0 : 2;
}
