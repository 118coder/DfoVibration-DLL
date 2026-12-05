// pvf.cpp — PVF 只读实现。格式与校验步骤与 dnf/pvf.py 完全一致：
//   header: i32 guidLen | guid | i32 version | i32 indexLen | i32 indexKey | i32 fileCount
//   index : 每 4 字节 plain = ror32(cipher ^ key, 6)，crc32(plain, seed=fileCount) == indexKey
//   条目  : i32 nameHash | i32 nameLen | name | i32 fileLen | i32 key | i32 offset
//   data  : seek(headerLen + indexLen + offset)，按 key 解，crc32(plain, seed=nameHash) == key
#include "pvf.h"

#include <zlib.h>

#include <cstring>
#include <cerrno>

#include <windows.h>
#include <string>
#include <vector>

// 与 asset.cpp/text.cpp 一致：路径按 UTF-8 传进来，用 _wfopen 打开（中文目录）。
static FILE* OpenUtf8(const std::string& path, const char* mode) {
    int n = MultiByteToWideChar(CP_UTF8, 0, path.c_str(), (int)path.size(), nullptr, 0);
    if (n <= 0) return nullptr;
    std::wstring w((size_t)n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, path.c_str(), (int)path.size(), &w[0], n);
    std::wstring m;
    for (const char* p = mode; *p; ++p) m.push_back((wchar_t)*p);
    return _wfopen(w.c_str(), m.c_str());
}

static uint32_t Ror32(uint32_t v, int bits) {
    return (v >> bits) | (v << (32 - bits));
}

uint32_t Pvf::DecryptWord(uint32_t w, uint32_t key) {
    return Ror32(w ^ key, 6);
}

std::string Pvf::Norm(const std::string& s) {
    std::string out = s;
    for (char& c : out) {
        if (c == '\\') c = '/';
        if (c >= 'A' && c <= 'Z') c = (char)(c - 'A' + 'a');
    }
    return out;
}

Pvf::~Pvf() {
    if (f_) fclose(f_);
}

static uint32_t ReadU32(const uint8_t* p) { uint32_t v; memcpy(&v, p, 4); return v; }
static int32_t ReadI32(const uint8_t* p) { int32_t v; memcpy(&v, p, 4); return v; }

bool Pvf::Open(const std::string& path, void (*log)(const char* fmt, ...)) {
    path_ = path;
    f_ = OpenUtf8(path, "rb");
    if (!f_) { if (log) log("pvf: fopen failed (errno=%d)", errno); return false; }
    if (fseek(f_, 0, SEEK_END) != 0) return false;
    long size = ftell(f_);
    if (size < 56) return false;
    if (fseek(f_, 0, SEEK_SET) != 0) return false;

    uint8_t head[64] = {};
    size_t got = fread(head, 1, sizeof(head), f_);
    if (got < 56) { if (log) log("pvf: short header %zu", got); return false; }
    int32_t guidLen = ReadI32(head);
    if (guidLen < 0 || guidLen > 256) { if (log) log("pvf: bad guidLen %d", guidLen); return false; }
    int32_t version = ReadI32(head + 4 + guidLen);
    int32_t indexLen = ReadI32(head + 8 + guidLen);
    uint32_t indexKey = ReadU32(head + 12 + guidLen);
    int32_t fileCount = ReadI32(head + 16 + guidLen);
    (void)version;
    if (indexLen < 0 || fileCount <= 0) { if (log) log("pvf: bad indexLen/Count %d/%d", indexLen, fileCount); return false; }
    long headerLen = 4 + guidLen + 16;

    std::vector<uint8_t> index((size_t)indexLen + 4, 0);
    if (fseek(f_, headerLen, SEEK_SET) != 0) return false;
    size_t rd = fread(index.data(), 1, (size_t)indexLen, f_);
    if (rd != (size_t)indexLen) { if (log) log("pvf: index read %zu/%d", rd, indexLen); return false; }
    size_t blocks = (size_t)indexLen / 4;
    for (size_t i = 0; i < blocks; ++i) {
        uint32_t w = ReadU32(index.data() + i * 4);
        uint32_t p = DecryptWord(w, indexKey);
        memcpy(index.data() + i * 4, &p, 4);
    }
    uint32_t crc = (uint32_t)crc32((uint32_t)fileCount, index.data(), (uInt)indexLen);
    if (crc != indexKey) {
        if (log) log("pvf: index crc mismatch (got %08X want %08X)", crc, indexKey);
        return false;
    }
    entries_.reserve((size_t)fileCount);
    size_t pos = 0;
    for (int i = 0; i < fileCount; ++i) {
        if (pos + 8 > (size_t)indexLen) return false;
        uint32_t nameHash = ReadU32(index.data() + pos); pos += 4;
        int32_t nameLen = ReadI32(index.data() + pos); pos += 4;
        if (nameLen < 0 || pos + (size_t)nameLen + 12 > (size_t)indexLen) return false;
        std::string name((const char*)index.data() + pos, (size_t)nameLen);
        pos += (size_t)nameLen;
        size_t z = name.find('\0');
        if (z != std::string::npos) name.resize(z);
        int32_t fileLen = ReadI32(index.data() + pos); pos += 4;
        uint32_t key = ReadU32(index.data() + pos); pos += 4;
        uint32_t offset = ReadU32(index.data() + pos); pos += 4;
        Entry e;
        e.offset = offset; e.length = (uint32_t)fileLen; e.key = key; e.hash = nameHash;
        entries_[Norm(name)] = e;
    }
    dataBase_ = headerLen + indexLen;
    if (log) log("pvf: %s files=%zu", path.c_str(), entries_.size());
    return true;
}

bool Pvf::Has(const std::string& name) const {
    return entries_.find(Norm(name)) != entries_.end();
}

bool Pvf::Read(const std::string& name, std::vector<uint8_t>& out) const {
    auto it = entries_.find(Norm(name));
    if (it == entries_.end()) return false;
    const Entry& e = it->second;
    uint32_t padded = (e.length + 3) & ~3u;
    if (fseek(f_, dataBase_ + (long)e.offset, SEEK_SET) != 0) return false;
    std::vector<uint8_t> buf(padded ? padded : 4, 0);
    if (fread(buf.data(), 1, padded, f_) != padded) return false;
    for (uint32_t i = 0; i + 4 <= padded; i += 4) {
        uint32_t w = ReadU32(buf.data() + i);
        uint32_t p = DecryptWord(w, e.key);
        memcpy(buf.data() + i, &p, 4);
    }
    uint32_t crc = (uint32_t)crc32(e.hash, buf.data(), (uInt)padded);
    if (crc != e.key) return false;
    out.assign(buf.begin(), buf.begin() + e.length);
    return true;
}

std::string Pvf::Text(const std::string& name) const {
    std::vector<uint8_t> b;
    if (!Read(name, b)) return std::string();
    return std::string((const char*)b.data(), b.size());
}