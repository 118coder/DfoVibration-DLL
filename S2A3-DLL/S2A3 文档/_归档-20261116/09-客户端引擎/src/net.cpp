// net.cpp — Winsock + entrance 握手实现
#include "net.h"

#include <cstdio>
#include <cstring>

#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>

#include "aes.h"
#include <zlib.h>

static const uint8_t kClass = 0x7C;

static void NullLog(const char* fmt, ...) { (void)fmt; }

bool DnfNet::Init() {
    WSADATA wsa;
    return WSAStartup(MAKEWORD(2, 2), &wsa) == 0;
}

void DnfNet::Shutdown() { WSACleanup(); }

DnfNet::Sock DnfNet::Connect(const std::string& host, int port, std::string& err) {
    SOCKET s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) { err = "socket() failed"; return 0; }
    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_port = htons((u_short)port);
    inet_pton(AF_INET, host.c_str(), &addr.sin_addr);
    if (connect(s, (sockaddr*)&addr, sizeof(addr)) != 0) {
        err = "connect failed";
        closesocket(s);
        return 0;
    }
    DWORD tv = 5000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof(tv));
    return (Sock)s;
}

void DnfNet::Close(Sock s) {
    if (s) closesocket((SOCKET)s);
}

bool DnfNet::SendAll(Sock s, const uint8_t* buf, int n) {
    int sent = 0;
    while (sent < n) {
        int r = send((SOCKET)s, (const char*)buf + sent, n - sent, 0);
        if (r <= 0) return false;
        sent += r;
    }
    return true;
}

bool DnfNet::RecvExact(Sock s, uint8_t* buf, int n, int timeoutMs) {
    int got = 0;
    while (got < n) {
        int r = recv((SOCKET)s, (char*)buf + got, n - got, 0);
        if (r <= 0) return false;
        got += r;
    }
    (void)timeoutMs;
    return true;
}

bool DnfNet::SendFrame(Sock s, uint8_t op, const std::vector<uint8_t>& payload) {
    uint32_t total = (uint32_t)(kHdrLen + payload.size());
    uint8_t hdr[kHdrLen] = {};
    hdr[0] = kClass;
    hdr[1] = op;
    memcpy(hdr + 2, &total, 4);
    hdr[10] = 1;
    if (!SendAll(s, hdr, kHdrLen)) return false;
    if (!payload.empty() && !SendAll(s, payload.data(), (int)payload.size())) return false;
    return true;
}

bool DnfNet::RecvFrame(Sock s, uint8_t& op, std::vector<uint8_t>& payload, int) {
    uint8_t hdr[kHdrLen];
    if (!RecvExact(s, hdr, kHdrLen, 5000)) return false;
    if (hdr[0] != 0 && hdr[0] != kClass) return false;
    if (hdr[10] != 1) return false;
    uint32_t total = 0;
    memcpy(&total, hdr + 2, 4);
    if (total < (uint32_t)kHdrLen || total > 65536) return false;
    op = hdr[1];
    payload.resize(total - kHdrLen);
    if (!payload.empty() && !RecvExact(s, payload.data(), (int)payload.size(), 5000)) return false;
    return true;
}

// zlib 解压
static bool ZInflate(const uint8_t* src, size_t n, std::vector<uint8_t>& out) {
    out.resize(n * 8 + 1024);
    uLongf dstLen = (uLongf)out.size();
    int r = uncompress(out.data(), &dstLen, src, (uLong)n);
    if (r != Z_OK) { out.clear(); return false; }
    out.resize(dstLen);
    return true;
}

// AES-128-ECB 解密（原地，长度须为 16 的倍数）
static void AesDecrypt(const uint8_t* key16, std::vector<uint8_t>& data) {
    struct AES_ctx ctx;
    AES_init_ctx(&ctx, key16);
    size_t blocks = data.size() / 16;
    for (size_t i = 0; i < blocks; ++i)
        AES_ECB_decrypt(&ctx, data.data() + i * 16);
}

bool DnfNet::ConnectEntrance(const std::string& host, int port, EntranceResult& out,
                             void (*log)(const char* fmt, ...)) {
    if (!log) log = NullLog;
    std::string err;
    Sock s = Connect(host, port, err);
    if (!s) { out.error = err; log("entrance connect failed: %s", err.c_str()); return false; }

    // 1) 0x0B hello
    if (!SendFrame(s, 0x0B, {0, 0, 0, 0})) { out.error = "send hello failed"; Close(s); return false; }
    log("entrance: sent 0x0B hello");

    // 2) 0x0C 握手包（11 头 + 4 + 32 字节密钥）
    uint8_t op = 0;
    std::vector<uint8_t> body;
    if (!RecvFrame(s, op, body) || op != 0x0C || body.size() < 36) {
        out.error = "no 0x0C handshake";
        log("entrance: expected 0x0C, got op=0x%02X len=%zu", op, body.size());
        Close(s);
        return false;
    }
    out.key.assign((const char*)body.data() + 4, 32);
    log("entrance: got 0x0C key=%02X%02X..%02X%02X", (uint8_t)out.key[0], (uint8_t)out.key[1],
        (uint8_t)out.key[30], (uint8_t)out.key[31]);

    // 3) 0x05 → 0x06 token
    SendFrame(s, 0x05, {});
    if (!RecvFrame(s, op, body) || op != 0x06) {
        out.error = "no 0x06 token";
        log("entrance: expected 0x06, got 0x%02X", op);
        Close(s);
        return false;
    }
    log("entrance: got 0x06 token (%zu bytes)", body.size());

    // 4) 客户端会先塞一个无包头的 16 字节 AES 块
    uint8_t block[16] = {};
    SendAll(s, block, 16);

    // 5) 0x09 → 0x0A 脚本（zlib(AES(script))）
    SendFrame(s, 0x09, {});
    if (!RecvFrame(s, op, body) || op != 0x0A) {
        out.error = "no 0x0A script";
        log("entrance: expected 0x0A, got 0x%02X", op);
        Close(s);
        return false;
    }
    {
        std::vector<uint8_t> comp = body, plain;
        if (ZInflate(comp.data(), comp.size(), plain)) {
            size_t use = plain.size() - (plain.size() % 16);
            plain.resize(use);
            AesDecrypt((const uint8_t*)out.key.data(), plain);
            char msg[128];
            snprintf(msg, sizeof(msg), "entrance: got 0x0A script plain=%zu bytes", plain.size());
            out.scriptHash = msg;
            log("%s", msg);
        } else {
            log("entrance: 0x0A inflate failed (%zu bytes)", body.size());
        }
    }

    // 6) 0x11 → 0x12 频道列表（zlib(AES(64B))）
    SendFrame(s, 0x11, {});
    if (!RecvFrame(s, op, body) || op != 0x12) {
        out.error = "no 0x12 channel list";
        log("entrance: expected 0x12, got 0x%02X", op);
        Close(s);
        return false;
    }
    {
        std::vector<uint8_t> plain;
        if (!ZInflate(body.data(), body.size(), plain) || plain.size() < 64) {
            out.error = "0x12 decode failed";
            log("entrance: 0x12 inflate/len failed");
            Close(s);
            return false;
        }
        AesDecrypt((const uint8_t*)out.key.data(), plain);
        char ip[32] = {0};
        memcpy(ip, plain.data() + 34, 15);
        uint32_t gport = 0;
        memcpy(&gport, plain.data() + 50, 4);
        out.gameIp = ip;
        out.gamePort = (int)gport;
        log("entrance: channel list -> game %s:%u", ip, gport);
    }

    // 7) 0x01 通知服务端进入频道；服务端在发过 0x12 后不会再回 0x03，
    //    所以这里只发不等（实测：等 0x03 会白等 5 秒超时）。
    SendFrame(s, 0x01, {});
    log("entrance: sent 0x01 channel ack (no reply expected) — handshake complete");

    Close(s);
    out.ok = true;
    return true;
}
