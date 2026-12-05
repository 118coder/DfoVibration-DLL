// net_game.cpp — M5b：游戏服登录（13B 上行 + 15B 下行 + g7 解码）
#include "net.h"

#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>

#include <zlib.h>

#include "aes.h"

#include <mutex>
#include <cstdlib>

std::vector<BagItem> g_bagItems;
OwnChar g_ownChar;
std::vector<TownUser> g_townUsers;
DungeonInfo g_dungeon;
std::vector<RoomMonster> g_roomMonsters;
uint8_t g_roomX = 0, g_roomY = 0, g_roomMode = 0;
unsigned g_roomVersion = 0;
unsigned g_moveFail = 0;
uint16_t g_roomMapIndex = 0;
uint16_t g_lastDeathSeq = 0;
uint32_t g_gold = 0;
unsigned g_buyEvents = 0;
uint8_t g_ownLevel = 1;
uint32_t g_ownExp = 0, g_expDelta = 0;
uint16_t g_fatigue = 0, g_fatigueMax = 0;
uint16_t g_lastBuySlot = 0;
uint32_t g_lastBuyItem = 0, g_lastBuyCount = 0;
unsigned g_sellEvents = 0;
uint16_t g_lastSellSlot = 0, g_lastSellCount = 0;
unsigned g_deathEvents = 0;
std::vector<DropItem> g_newDrops;
std::vector<uint16_t> g_pickedUp;
std::vector<SkillEntry> g_skills;
uint16_t g_skillPoints = 0;
std::vector<uint16_t> g_questIds;
uint8_t g_questLevel = 0;
uint8_t g_townId = 0, g_townArea = 0;

// noti2 subtype0 = 自己/单个角色的完整信息。
// 布局来源（可追溯）：
//   1) 真实客户端解析器 0x461D4A 起（subtype 0/2 共用入口；0x461D9E 判 subtype==2 才 push 列表）；
//   2) 真实服抓包 bicap4（subtype0，actor 1，247B）逐字段对齐；
//   3) 本机模拟服务端实际发出的 body（本次 225B）逐字节复核。
//   u8 subtype | u16 count | 每条：u16 actorId | u32 nameLen | name |
//   u8×6 flags | u8 equipCount | equipCount × 14B(slot,itemId,flags,avatar,enchant) |
//   73B 固定尾 + u32 公会名长度 + 公会名
// noti2 subtype2 = 选角列表（每条的 u16 是栏位号 0..19，不是 actorId）。
// 布局来源：开工提示-最新.md §11.2（bicap4 逐字节对齐，382B 全消费）+ 本次实际 1288B 复核。
// 每条：u16 slot | u32 nameLen | name | u8x6 flags | u8 equipCount |
//       equipCount x 14B | 8B 名称装饰卡 | 15B 尾部
struct RosterRec { uint16_t slot; std::string name; uint8_t equips; };
static bool ParseNoti2Sub2(const std::vector<uint8_t>& p, std::vector<RosterRec>& out, size_t& endPos) {
    size_t o = 0;
    endPos = 0;
    if (p.size() < 3 || p[0] != 2) return false;
    uint16_t cnt = 0;
    memcpy(&cnt, &p[1], 2);
    o = 3;
    for (uint16_t i = 0; i < cnt; ++i) {
        if (o + 6 > p.size()) { endPos = o; return false; }
        RosterRec r{};
        memcpy(&r.slot, &p[o], 2); o += 2;
        uint32_t nl = 0;
        memcpy(&nl, &p[o], 4); o += 4;
        if (nl > 64 || o + nl > p.size()) { endPos = o; return false; }
        r.name.assign((const char*)&p[o], nl); o += nl;
        if (o + 6 + 1 > p.size()) { endPos = o; return false; }
        o += 6;
        uint8_t eq = p[o++];
        r.equips = eq;
        if (eq > 32 || o + (size_t)eq * 14 > p.size()) { endPos = o; return false; }
        o += (size_t)eq * 14;
        if (o + 8 + 15 > p.size()) { endPos = o; return false; }
        o += 8 + 15;
        out.push_back(r);
    }
    endPos = o;
    return true;
}

static bool ParseNoti2Sub0(const std::vector<uint8_t>& p, OwnChar& oc, size_t& endPos) {
    size_t o = 0;
    endPos = 0;
    if (p.size() < 4 || p[0] != 0) return false;
    o = 1;
    uint16_t cnt = 0;
    memcpy(&cnt, &p[o], 2); o += 2;              // 条数（单人=1）
    if (o + 6 > p.size()) return false;
    uint16_t actor = 0;
    memcpy(&actor, &p[o], 2); o += 2;
    uint32_t nameLen = 0;
    memcpy(&nameLen, &p[o], 4); o += 4;
    if (nameLen > 64 || o + nameLen > p.size()) return false;
    std::string name((const char*)&p[o], nameLen); o += nameLen;
    if (o + 6 + 1 > p.size()) return false;
    o += 6;                                       // 6B flags（含义未定，位置已实测）
    uint8_t eqn = p[o++];
    std::vector<OwnChar::Equip> eqs;
    for (uint8_t i = 0; i < eqn; ++i) {
        if (o + 14 > p.size()) return false;
        OwnChar::Equip e{};
        e.slot = p[o];
        memcpy(&e.itemId, &p[o + 1], 4);
        e.flags = p[o + 5];
        memcpy(&e.avatar, &p[o + 6], 4);
        memcpy(&e.enchant, &p[o + 10], 4);
        o += 14;
        eqs.push_back(e);
    }
    if (o + 73 + 4 > p.size()) { endPos = o; return false; }
    o += 73;                                      // 固定尾 73B
    uint32_t glen = 0;
    memcpy(&glen, &p[o], 4); o += 4;
    std::string guild;
    if (glen <= 64 && o + glen <= p.size()) {
        guild.assign((const char*)&p[o], glen);
        o += glen;
    }
    endPos = o;
    if (cnt < 1) return false;
    oc.actorId = actor;
    oc.name = name;
    oc.guild = guild;
    oc.equips = eqs;
    oc.ok = true;
    return true;
}

// 上行固定密钥（ACT5 服务端 UpstreamCipher.DEFAULT_KEY）
static const char kUpKey[17] = "7:;:78675;51;385";

// g7：解码是 (b ror2) ^ 0xB5
static uint8_t G7(uint8_t b) {
    uint8_t r = (uint8_t)(((b >> 2) | (b << 6)) & 0xFF);
    return (uint8_t)(r ^ 0xB5);
}

// 下行包体有两层：大包是 zlib( g7(明文) )，小包是 g7(明文)。
// 依据：真实服抓包 bicap4（tools\decode_bicap4_op2.py）与 02-模拟服务端 的发送路径；
// 0x78 是 zlib 头，先 inflate 再 g7，否则 g7(0x78)=0xAB 会当成 subtype。
static bool ZInflateAll(const std::vector<uint8_t>& in, std::vector<uint8_t>& out) {
    z_stream zs = {};
    if (inflateInit(&zs) != Z_OK) return false;
    zs.next_in = (Bytef*)in.data();
    zs.avail_in = (uInt)in.size();
    out.clear();
    uint8_t buf[8192];
    int r = Z_OK;
    while (r == Z_OK) {
        zs.next_out = buf;
        zs.avail_out = (uInt)sizeof(buf);
        r = inflate(&zs, Z_NO_FLUSH);
        out.insert(out.end(), buf, buf + (sizeof(buf) - zs.avail_out));
        if (out.size() > (4u << 20)) break;
    }
    inflateEnd(&zs);
    return (r == Z_STREAM_END) && !out.empty();
}

// body(线上) -> plain(明文)：先去 zlib（若有），再做 g7。
static bool DecodeBody(const std::vector<uint8_t>& body, std::vector<uint8_t>& plain) {
    std::vector<uint8_t> mid;
    bool inflated = false;
    if (body.size() >= 2 && body[0] == 0x78) {
        inflated = ZInflateAll(body, mid);
    }
    if (!inflated) mid = body;
    plain.resize(mid.size());
    for (size_t i = 0; i < mid.size(); ++i) plain[i] = G7(mid[i]);
    return true;
}

static void AesEnc(std::vector<uint8_t>& data) {
    struct AES_ctx ctx;
    AES_init_ctx(&ctx, (const uint8_t*)kUpKey);
    for (size_t i = 0; i + 16 <= data.size(); i += 16)
        AES_ECB_encrypt(&ctx, data.data() + i);
}

static bool SendAll(SOCKET s, const uint8_t* p, int n) {
    int sent = 0;
    while (sent < n) {
        int r = send(s, (const char*)p + sent, n - sent, 0);
        if (r <= 0) return false;
        sent += r;
    }
    return true;
}

static bool RecvAll(SOCKET s, uint8_t* p, int n) {
    int got = 0;
    while (got < n) {
        int r = recv(s, (char*)p + got, n - got, 0);
        if (r <= 0) return false;
        got += r;
    }
    return true;
}

// 上行包：13 字节头 + AES 包体（包体补齐到 16 的倍数）
// 会话期上行用的 socket / 序号（供主线程发 op37；GameLogin 阻塞在收包循环里）
static SOCKET g_upSock = INVALID_SOCKET;
static std::mutex g_upMutex;
static uint16_t g_upSeq = 2;
// 进世界后保持连接（op37 需要会话一直在），引擎退出时置 false
static volatile bool g_netKeep = true;
// 引擎进城镇的初始落点（与 main 里的 g_px/g_py 同值；op37 首包用它）
uint16_t g_startX = 474, g_startY = 234;
void NetStopSession() { g_netKeep = false; }

static bool SendUp(SOCKET s, uint16_t opcode, std::vector<uint8_t> body, uint16_t seq, std::string& err) {
    while (body.size() % 16) body.push_back(0);
    AesEnc(body);
    uint32_t total = (uint32_t)(13 + body.size());
    uint8_t hdr[13] = {};
    hdr[0] = 1;
    memcpy(hdr + 1, &opcode, 2);
    memcpy(hdr + 3, &total, 4);
    memcpy(hdr + 11, &seq, 2);
    if (!SendAll(s, hdr, 13)) { err = "send hdr failed"; return false; }
    if (!body.empty() && !SendAll(s, body.data(), (int)body.size())) { err = "send body failed"; return false; }
    return true;
}

// 下行包：15 字节头 + 明文包体
static bool RecvDown(SOCKET s, uint16_t& opcode, std::vector<uint8_t>& body, std::string& err) {
    uint8_t hdr[15];
    if (!RecvAll(s, hdr, 15)) { err = "recv hdr failed"; return false; }
    uint32_t total = 0;
    memcpy(&total, hdr + 3, 4);
    if (total < 15 || total > 1 << 20) { err = "bad length"; return false; }
    memcpy(&opcode, hdr + 1, 2);
    body.resize(total - 15);
    if (!body.empty() && !RecvAll(s, body.data(), (int)body.size())) { err = "recv body failed"; return false; }
    return true;
}

void NetSendPosition(uint16_t x, uint16_t y, uint8_t dir) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    memcpy(body.data(), &x, 2);
    memcpy(body.data() + 2, &y, 2);
    body[4] = dir;
    std::string err;
    SendUp(g_upSock, 37, body, g_upSeq++, err);
}

// 不做 AES/补块的原始上行（op422 专用：包长不是 16 的整数倍）
static bool SendRaw(SOCKET s, uint16_t opcode, const std::vector<uint8_t>& body, uint16_t seq,
                    std::string& err) {
    uint32_t total = (uint32_t)(13 + body.size());
    uint8_t hdr[13] = {};
    hdr[0] = 1;
    memcpy(hdr + 1, &opcode, 2);
    memcpy(hdr + 3, &total, 4);
    memcpy(hdr + 11, &seq, 2);
    if (!SendAll(s, hdr, 13)) { err = "send hdr failed"; return false; }
    if (!body.empty() && !SendAll(s, body.data(), (int)body.size())) { err = "send body failed"; return false; }
    return true;
}

void NetSendBuyItem(uint32_t itemId, uint32_t count, uint32_t shopNo) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    memcpy(body.data(), &itemId, 4);
    memcpy(body.data() + 4, &count, 4);
    memcpy(body.data() + 8, &shopNo, 4);
    std::string err;
    SendUp(g_upSock, 21, body, g_upSeq++, err);
}

void NetSendMoveMap(uint8_t x, uint8_t y) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    body[0] = x;
    body[1] = y;
    std::string err;
    SendUp(g_upSock, 48, body, g_upSeq++, err);
}

void NetSendFinishLoading() {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    static const uint8_t kBody[16] = {0x01, 0x02, 0x07, 0x01, 0x28, 0x04, 0x2D, 0xD1,
                                      0, 0, 0, 0, 0, 0, 0, 0};
    std::vector<uint8_t> body(kBody, kBody + 16);
    std::string err;
    SendUp(g_upSock, 297, body, g_upSeq++, err);
}

void NetSendSellItem(uint8_t container, uint16_t slot, uint16_t count) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    body[0] = container;
    memcpy(body.data() + 1, &slot, 2);
    memcpy(body.data() + 3, &count, 2);
    std::string err;
    SendUp(g_upSock, 24, body, g_upSeq++, err);
}

void NetSendPickup(uint16_t itemNo) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    memcpy(body.data(), &itemNo, 2);
    std::string err;
    SendUp(g_upSock, 46, body, g_upSeq++, err);
}

void NetSendKillReport() {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    // 载荷：真实客户端是逐包混淆，服务端不解析它；这里放 12 字节任意值凑长度
    std::vector<uint8_t> body(17 + 12, 0);
    uint32_t n = (uint32_t)body.size() - 4;
    memcpy(body.data(), &n, 4);
    uint16_t magic = 0x0010, nn = (uint16_t)n;
    memcpy(body.data() + 5, &nn, 2);
    memcpy(body.data() + 7, &magic, 2);
    uint32_t nonce = (uint32_t)GetTickCount() * 2654435761u;
    memcpy(body.data() + 9, &nonce, 4);
    body[16] = (uint8_t)(1 + (nonce % 19));
    std::string err;
    SendRaw(g_upSock, 422, body, g_upSeq++, err);
}

void NetSendSelectDungeon(uint16_t index, uint8_t difficulty, uint8_t type) {
    std::lock_guard<std::mutex> lk(g_upMutex);
    if (g_upSock == INVALID_SOCKET) return;
    std::vector<uint8_t> body(16, 0);
    memcpy(body.data(), &index, 2);
    body[2] = difficulty;
    body[3] = type;
    std::string err;
    SendUp(g_upSock, 16, body, g_upSeq++, err);
}

bool DnfNet::GameLogin(const std::string& host, int port, GameResult& out,
                       void (*log)(const char* fmt, ...)) {

    if (!log) log = nullptr;
    std::string err;
    SOCKET s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) { out.error = "socket failed"; return false; }
    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_port = htons((u_short)port);
    inet_pton(AF_INET, host.c_str(), &addr.sin_addr);
    if (connect(s, (sockaddr*)&addr, sizeof(addr)) != 0) {
        out.error = "game connect failed";
        closesocket(s);
        return false;
    }
    DWORD tv = 3000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof(tv));
    if (log) log("game: connected %s:%d", host.c_str(), port);
    {
        std::lock_guard<std::mutex> lk(g_upMutex);
        g_upSock = s;
        g_upSeq = 3;
    }

    // 1) op1 登录（服务端不解析包体，只回登录应答）
    if (!SendUp(s, 1, std::vector<uint8_t>(16, 0), 0, err)) {
        out.error = err;
        closesocket(s);
        return false;
    }
    if (log) log("game: sent op1 login");

    // 2) 读登录应答
    uint16_t op = 0;
    std::vector<uint8_t> body;
    bool sentSelect = false;
    int noti13[16] = {0};
    int noti2 = 0;
    DWORD t0 = GetTickCount();
    bool enteredWorld = false;
    while (GetTickCount() - t0 < 6000 || (enteredWorld && g_netKeep)) {
        if (!RecvDown(s, op, body, err)) {
            if (enteredWorld) {
                // 进世界之后：读超时就继续等（保持会话，op37 才能继续发）
                if (!g_netKeep) break;
                Sleep(5);
                continue;
            }
            if (out.frames == 0) { out.error = err; }
            break;
        }
        ++out.frames;
        // 下行包体：zlib(可选) + g7
        std::vector<uint8_t> plain;
        DecodeBody(body, plain);
        static const bool logAll = getenv("DNF_LOGALL") != nullptr;
        if (logAll) {
            char hex[80] = {0};
            for (size_t i = 0; i < plain.size() && i < 12; ++i)
                snprintf(hex + i * 3, 4, "%02X ", plain[i]);
            log("game: op=%u wire=%zu plain=%zu [%s]", (unsigned)op, body.size(), plain.size(), hex);
        }

        if (op == 1 && out.loginBytes == 0) {
            out.loginBytes = (int)body.size();
            if (log) log("game: login reply op=1 bytes=%d (g7: %02X %02X %02X %02X)", (int)body.size(),
                plain[0], plain[1], plain[2], plain[3]);
            // 3) 选角：op4 = u32 index(17) + 12 字节 0
            if (!sentSelect) {
                std::vector<uint8_t> sel(16, 0);
                uint32_t idx = 17;
                memcpy(sel.data(), &idx, 4);
                SendUp(s, 4, sel, 1, err);
                sentSelect = true;
                if (log) log("game: sent op4 select-character index=17");
            }
            continue;
        }
        if (op == 13 && plain.size() >= 3) {
            uint8_t lt = plain[0];
            uint16_t cnt = 0;
            memcpy(&cnt, plain.data() + 1, 2);
            if (lt < 16) noti13[lt] = cnt;
            // noti13 行 = 26 字节：u16 slot / u32 itemId / u32 qty / u8 attr / u16 dur /
            //                 u8 seal / u32 enchant / u8 ampType / u16 ampVal / u32 ext / u8 avaCnt
            if (lt == 0 && plain.size() > 3) {
                g_bagItems.clear();
                size_t p = 3;
                for (uint16_t i = 0; i < cnt; ++i) {
                    // 定长 26 字节：slot2/item4/qty4/attr1/dur2/seal1/ench4/ampT1/ampV2/ext4/avaCnt1
                    // 行尾还有 avatar 数组：u8 count + count*u32 → 变长
                    if (p + 26 > plain.size()) break;
                    const uint8_t* row = plain.data() + p;
                    BagItem bi;
                    uint16_t slot16 = 0;
                    memcpy(&slot16, row, 2);
                    bi.slot = (uint8_t)slot16;
                    memcpy(&bi.itemId, row + 2, 4);
                    uint32_t qty = 0;
                    memcpy(&qty, row + 6, 4);
                    bi.count = (uint16_t)(qty > 0xFFFF ? 0xFFFF : qty);
                    // 行 0..2 是货币/金币之类的伪行（slot 0 item 0 qty=金币值；
                    // slot 1/2 是其它货币），真实物品从 slot 3 开始（实测与 items.db 一致：
                    // row3 = slot 3 item 1106、row4 = slot 4 item 27000）
                    if (bi.itemId != 0 && bi.slot >= 3) g_bagItems.push_back(bi);
                    size_t rowLen = 26 + (size_t)row[25] * 4;
                    if (p + rowLen > plain.size()) break;
                    p += rowLen;
                }
                if (log) {
                    log("game: bag parsed %zu/%u rows, tail offset=%zu/%zu",
                        g_bagItems.size(), (unsigned)cnt, p, plain.size());
                    {
                        char hx[420] = {0};
                        for (int b = 0; b < 130 && b < (int)plain.size(); ++b)
                            snprintf(hx + b * 3, 4, "%02X ", plain[(size_t)b]);
                        log("game: noti13[0] head130=%s", hx);
                    }
                }

                if (log) log("game: parsed %zu bag rows (first slot=%u id=%u)", g_bagItems.size(),
                             (unsigned)g_bagItems[0].slot, g_bagItems[0].itemId);
            }
            if (log) log("game: noti13 listType=%u count=%u (%zu B)", (unsigned)lt, (unsigned)cnt, body.size());
        } else if (op == 2) {
            ++noti2;
            uint8_t sub = plain.empty() ? 0xFF : plain[0];
            uint16_t cnt = 0;
            if (plain.size() >= 3) memcpy(&cnt, plain.data() + 1, 2);
            if (log) log("game: noti2 subtype=%u count=%u plain=%zu B wire=%zu B", (unsigned)sub,
                         (unsigned)cnt, plain.size(), body.size());
            if (sub == 2) {
                std::vector<RosterRec> roster;
                size_t endp = 0;
                bool ok = ParseNoti2Sub2(plain, roster, endp);
                if (log) {
                    char buf[512];
                    int n = snprintf(buf, sizeof(buf), "game: noti2[2] roster=%zu", roster.size());
                    for (size_t i = 0; i < roster.size() && i < 6 && n < (int)sizeof(buf) - 24; ++i)
                        n += snprintf(buf + n, sizeof(buf) - n, " [%u]%s(%u)",
                                      (unsigned)roster[i].slot, roster[i].name.c_str(),
                                      (unsigned)roster[i].equips);
                    log("%s", buf);
                    log("game: noti2[2] cursor=%zu/%zu %s", endp, plain.size(),
                        (ok && endp == plain.size()) ? "EOF-OK" : "EOF-MISMATCH");
                }
            }
            if (sub == 0) {
                size_t endp = 0;
                bool ok = ParseNoti2Sub0(plain, g_ownChar, endp);
                if (log) {
                    char buf[512];
                    int n = snprintf(buf, sizeof(buf), "game: noti2[0] own-char actor=%u name=%s equips=%zu",
                                     (unsigned)g_ownChar.actorId, g_ownChar.name.c_str(),
                                     g_ownChar.equips.size());
                    for (size_t i = 0; i < g_ownChar.equips.size() && n < (int)sizeof(buf) - 16; ++i)
                        n += snprintf(buf + n, sizeof(buf) - n, " %u:%u",
                                      (unsigned)g_ownChar.equips[i].slot,
                                      (unsigned)g_ownChar.equips[i].itemId);
                    log("%s", buf);
                    log("game: noti2[0] cursor=%zu/%zu %s guild=%s", endp, plain.size(),
                        (ok && endp == plain.size()) ? "EOF-OK" : "EOF-MISMATCH",
                        g_ownChar.guild.empty() ? "(none)" : g_ownChar.guild.c_str());
                }
                // 真实客户端在「自己的实体」出现之后立刻上报一次落点（op37）。
                // 服务端收到才发 noti23（区域）/noti24（城镇用户表）/noti136（进世界完成）。
                static bool sentFirstPos = false;
                if (!sentFirstPos) {
                    sentFirstPos = true;
                    NetSendPosition((uint16_t)g_startX, (uint16_t)g_startY, 5);
                    if (log) log("game: sent op37 initial position (%u,%u)", (unsigned)g_startX,
                                 (unsigned)g_startY);
                }
            }
        } else if (op == 24 && plain.size() >= 4 && (plain.size() - 4) % 8 == 0) {
            // TOWN_USERS：u8 town | u8 area | u16 count | count x 8B
            // 注意：op24 同时是「出售应答」（10B/2B），所以这里必须按尺寸排除（4+8n）
            if (plain.size() >= 4) {
                g_townId = plain[0];
                g_townArea = plain[1];
                uint16_t n = 0;
                memcpy(&n, plain.data() + 2, 2);
                g_townUsers.clear();
                size_t p = 4;
                for (uint16_t i = 0; i < n && p + 8 <= plain.size(); ++i, p += 8) {
                    TownUser u;
                    memcpy(&u.id, plain.data() + p, 2);
                    memcpy(&u.x, plain.data() + p + 2, 2);
                    memcpy(&u.y, plain.data() + p + 4, 2);
                    u.dir = plain[p + 6];
                    u.state = plain[p + 7];
                    g_townUsers.push_back(u);
                }
                if (log) {
                    char ids[128] = {0};
                    for (size_t i = 0; i < g_townUsers.size() && i < 4; ++i) {
                        char one[32];
                        snprintf(one, sizeof(one), " %u@%u,%u", (unsigned)g_townUsers[i].id,
                                 (unsigned)g_townUsers[i].x, (unsigned)g_townUsers[i].y);
                        strncat(ids, one, sizeof(ids) - strlen(ids) - 1);
                    }
                    log("game: noti24 town=%u area=%u users=%u/%u (%zu B)%s self-actor=%u",
                        (unsigned)g_townId, (unsigned)g_townArea, (unsigned)g_townUsers.size(),
                        (unsigned)n, plain.size(), ids, (unsigned)g_ownChar.actorId);
                }
            }
        } else if (op == 28) {
            // DUNGEON_INFO：u16 副本号 | u8 难度 | u8 迷宫号 | u8 bossX | u8 bossY
            if (plain.size() >= 6) {
                memcpy(&g_dungeon.id, plain.data(), 2);
                g_dungeon.difficulty = plain[2];
                g_dungeon.maze = plain[3];
                g_dungeon.bossX = plain[4];
                g_dungeon.bossY = plain[5];
                if (log)
                    log("game: noti28 dungeon=%u diff=%u maze=%u boss=%u,%u", (unsigned)g_dungeon.id,
                        (unsigned)g_dungeon.difficulty, (unsigned)g_dungeon.maze,
                        (unsigned)g_dungeon.bossX, (unsigned)g_dungeon.bossY);
            }
        } else if (op == 29) {
            // START_MAP
            if (plain.size() >= 6) {
                g_roomX = plain[0];
                g_roomY = plain[1];
                uint32_t seed = 0;
                memcpy(&seed, plain.data() + 2, 4);
                uint8_t hellDiff = plain[6], hellAppeared = plain[7];
                g_roomMode = plain[8];
    ++g_roomVersion;
                g_roomMonsters.clear();
                size_t p = 9;
                if (g_roomMode == 1 || g_roomMode == 2) {
                    if (p + 2 <= plain.size()) { memcpy(&g_roomMapIndex, plain.data() + p, 2); p += 2; }
                    uint8_t n = (p < plain.size()) ? plain[p++] : 0;
                    for (uint8_t i = 0; i < n && p + 14 <= plain.size(); ++i, p += 14) {
                        RoomMonster m;
                        memcpy(&m.spawn, plain.data() + p, 2);
                        memcpy(&m.seq, plain.data() + p + 6, 2);
                        memcpy(&m.monId, plain.data() + p + 8, 2);
                        m.level = plain[p + 10];
                        m.type = plain[p + 11];
                        g_roomMonsters.push_back(m);
                    }
                }
                if (log) {
                    char ids[192] = {0};
                    for (size_t i = 0; i < g_roomMonsters.size() && i < 6; ++i) {
                        char one[40];
                        snprintf(one, sizeof(one), " #%u(%u,Lv%u,t%u)",
                                 (unsigned)g_roomMonsters[i].seq, (unsigned)g_roomMonsters[i].monId,
                                 (unsigned)g_roomMonsters[i].level, (unsigned)g_roomMonsters[i].type);
                        strncat(ids, one, sizeof(ids) - strlen(ids) - 1);
                    }
                    log("game: noti29 room=%u,%u seed=%08X mode=%u map=%u hell=%u/%u monsters=%zu%s",
                        (unsigned)g_roomX, (unsigned)g_roomY, seed, (unsigned)g_roomMode,
                        (unsigned)g_roomMapIndex, (unsigned)hellDiff, (unsigned)hellAppeared,
                        g_roomMonsters.size(), ids);
                }
            }
        } else if (op == 24 && plain.size() == 2) {
            if (log) log("game: sell rejected code=%u", (unsigned)plain[1]);
        } else if (op == 24 && plain.size() >= 10) {
            // 出售应答：u8 ok | u32 金币 | u8 容器 | u16 槽 | u16 件数
            uint8_t ok = plain[0];
            uint32_t gold = 0;
            uint16_t slot = 0, cnt = 0;
            memcpy(&gold, plain.data() + 1, 4);
            memcpy(&slot, plain.data() + 6, 2);
            memcpy(&cnt, plain.data() + 8, 2);
            if (ok) {
                g_gold = gold;
                g_lastSellSlot = slot;
                g_lastSellCount = cnt;
                ++g_sellEvents;
                if (log) log("game: sell ok slot=%u x%u gold=%u", (unsigned)slot, (unsigned)cnt,
                             (unsigned)gold);
            } else if (log) {
                log("game: sell failed code=%u", plain.size() >= 2 ? (unsigned)plain[1] : 0u);
            }
        } else if (op == 21 && plain.size() == 38) {   // 购买应答固定 38B（B+4I+H+I+I+B+H+I+I）
            // 购买应答（flag-first）：ok | 金币 | … | 槽 | 物品 | 数量
            uint8_t ok = plain[0];
            uint32_t gold = 0, itemId = 0, count = 0;
            uint16_t slot = 0;
            memcpy(&gold, plain.data() + 1, 4);
            memcpy(&slot, plain.data() + 17, 2);
            memcpy(&itemId, plain.data() + 19, 4);
            memcpy(&count, plain.data() + 23, 4);
            if (ok) {
                g_gold = gold;
                g_lastBuySlot = slot;
                g_lastBuyItem = itemId;
                g_lastBuyCount = count;
                ++g_buyEvents;
                if (log) log("game: buy ok item=%u x%u slot=%u gold=%u", (unsigned)itemId,
                             (unsigned)count, (unsigned)slot, (unsigned)gold);
            } else if (log) {
                log("game: buy failed code=%u", plain.size() >= 2 ? (unsigned)plain[1] : 0u);
            }
        } else if (op == 19) {
            // SKILLINFO：两页
            g_skills.clear();
            size_t p = 0;
            for (int page = 0; page < 2 && p + 3 <= plain.size(); ++page) {
                uint16_t pts = 0;
                memcpy(&pts, plain.data() + p, 2);
                p += 2;
                if (page == 0) g_skillPoints = pts;
                uint8_t n = plain[p++];
                for (uint8_t i = 0; i < n && p + 4 <= plain.size(); ++i) {
                    uint8_t a = plain[p], b = plain[p + 1], c = plain[p + 2], m = plain[p + 3];
                    SkillEntry e;
                    e.id = b;
                    e.level = c;
                    g_skills.push_back(e);
                    p += 4 + m;
                }
                if (p >= plain.size()) break;
                uint8_t pp = plain[p++];
                p += (size_t)pp * 3;
            }
            if (log) {
                char ids[192] = {0};
                for (size_t i = 0; i < g_skills.size() && i < 8; ++i) {
                    char one[24];
                    snprintf(one, sizeof(one), " %u:Lv%u", (unsigned)g_skills[i].id,
                             (unsigned)g_skills[i].level);
                    strncat(ids, one, sizeof(ids) - strlen(ids) - 1);
                }
                log("game: noti19 skills=%zu pts=%u%s", g_skills.size(), (unsigned)g_skillPoints, ids);
            }
        } else if (op == 37 && plain.size() >= 5) {
            // EXP 通知（下行 op37，注意与上行 op37 位置包无关）
            uint8_t lv = plain[0];
            uint32_t exp = 0;
            memcpy(&exp, plain.data() + 1, 4);
            if (exp > g_ownExp) g_expDelta = exp - g_ownExp;
            g_ownLevel = lv;
            g_ownExp = exp;
            if (log) log("game: noti37 exp level=%u total=%u (+%u)", (unsigned)g_ownLevel,
                         (unsigned)g_ownExp, (unsigned)g_expDelta);
        } else if (op == 36 && plain.size() >= 8) {
            // 疲劳：u16 总 | u16 上限 | u16 已用 | u16 成长
            uint16_t tot = 0, mx = 0;
            memcpy(&tot, plain.data(), 2);
            memcpy(&mx, plain.data() + 2, 2);
            g_fatigue = tot;
            g_fatigueMax = mx;
            if (log) log("game: noti36 fatigue %u/%u", (unsigned)tot, (unsigned)mx);
        } else if (op == 48) {
            // 换房应答：失败 = u8 0 + u8 错误码（2B）；成功不发 cmd48，直接发 noti29
            if (plain.size() == 2 && plain[0] == 0) {
                ++g_moveFail;
                if (log) log("game: move_map rejected error=%u", (unsigned)plain[1]);
            }
        } else if (op == 39) {
            // 拾取回执：u16 itemNo | u16 picker | ...
            if (plain.size() >= 2) {
                uint16_t ino = 0;
                memcpy(&ino, plain.data(), 2);
                g_pickedUp.push_back(ino);
                if (log) log("game: noti39 picked itemNo=%u", (unsigned)ino);
            }
        } else if (op == 21) {
            // QUEST_LIST：u8 等级 | u16 条数 | 条数 x u16 questId
            uint16_t qn = 0;
            if (plain.size() >= 3) memcpy(&qn, plain.data() + 1, 2);
            if (plain.size() >= 3 && plain.size() == 3 + (size_t)qn * 2) {
                g_questLevel = plain[0];
                uint16_t n = qn;
                g_questIds.clear();
                for (uint16_t i = 0; i < n && 3 + (size_t)i * 2 + 2 <= plain.size(); ++i) {
                    uint16_t q = 0;
                    memcpy(&q, plain.data() + 3 + (size_t)i * 2, 2);
                    g_questIds.push_back(q);
                }
                if (log) log("game: noti21 quests=%zu level=%u", g_questIds.size(), (unsigned)g_questLevel);
            }
        } else if (op == 38) {
            // DIE_MONSTER：u16 怪物编号 + 掉落表
            if (plain.size() >= 2) {
                uint16_t seq = 0;
                memcpy(&seq, plain.data(), 2);
                uint8_t dn = plain.size() >= 3 ? plain[2] : 0;
                if (log) log("game: noti38 die seq=%u drops=%u", (unsigned)seq, (unsigned)dn);
                g_lastDeathSeq = seq;
                g_deathEvents++;
                size_t dp = 3;
                for (uint8_t i = 0; i < dn && dp + 22 <= plain.size(); ++i, dp += 22) {
                    DropItem d;
                    memcpy(&d.itemNo, plain.data() + dp, 2);
                    memcpy(&d.itemId, plain.data() + dp + 2, 4);
                    memcpy(&d.count, plain.data() + dp + 6, 4);
                    g_newDrops.push_back(d);
                    if (log) log("game: noti38 drop itemNo=%u item=%u x%u", (unsigned)d.itemNo,
                                 (unsigned)d.itemId, (unsigned)d.count);
                }
            }
        } else if (op == 23) {
            if (!enteredWorld) {
                enteredWorld = true;
                if (log) log("game: noti23 area-change -> 保持会话");
            }
        } else if (op == 136) {
            if (log) log("game: enter-world-complete (op136), 保持会话");
            enteredWorld = true;
        }
    }

    char buf[256];
    snprintf(buf, sizeof(buf), "type0=%d type1=%d type2=%d type7=%d type11=%d",
             noti13[0], noti13[1], noti13[2], noti13[7], noti13[11]);
    out.items = buf;
    snprintf(buf, sizeof(buf), "noti2 x%d", noti2);
    out.chars = buf;
    out.ok = out.frames > 0;
    if (log) log("game: frames=%d  %s  %s", out.frames, out.items.c_str(), out.chars.c_str());
    {
        std::lock_guard<std::mutex> lk(g_upMutex);
        g_upSock = INVALID_SOCKET;
    }
    closesocket(s);
    return out.ok;
}
