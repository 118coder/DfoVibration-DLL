// asset_db.cpp — 只读 NPK 索引（不进内存整包），支持 1000+ 个 NPK 的按名查找。
#include "asset_db.h"

#include <windows.h>

#include <algorithm>
#include <cstdio>
#include <cstring>

static const std::string& NameKey() {
    static const std::string k = [] {
        std::string s = "puchikon@neople dungeon and fighter ";
        while (s.size() < 256) s += "DNF";
        s.resize(256);
        return s;
    }();
    return k;
}

static std::string DecodeName(const uint8_t* enc) {
    const std::string& key = NameKey();
    std::string out;
    for (int i = 0; i < 256; ++i) {
        char c = (char)(enc[i] ^ (uint8_t)key[i]);
        if (c == 0) break;
        out.push_back(c);
    }
    return out;
}

static std::string Lower(std::string s) {
    for (auto& c : s) c = (char)tolower((unsigned char)c);
    return s;
}

static std::wstring Utf8ToWide(const std::string& s) {
    if (s.empty()) return std::wstring();
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), nullptr, 0);
    std::wstring w((size_t)n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    return w;
}

static FILE* OpenU8(const std::string& p, const wchar_t* mode) {
    return _wfopen(Utf8ToWide(p).c_str(), mode);
}

// 递归枚举目录里的 *.npk（小写比较）
static void ListNpk(const std::string& dir, std::vector<std::string>& out) {
    std::string pattern = dir + "\\*";
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW(Utf8ToWide(pattern).c_str(), &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        std::wstring wname(fd.cFileName);
        int n = WideCharToMultiByte(CP_UTF8, 0, wname.c_str(), (int)wname.size(), nullptr, 0, nullptr, nullptr);
        std::string name((size_t)n, '\0');
        WideCharToMultiByte(CP_UTF8, 0, wname.c_str(), (int)wname.size(), &name[0], n, nullptr, nullptr);
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
            if (name != "." && name != "..") ListNpk(dir + "\\" + name, out);
        } else {
            std::string low = Lower(name);
            if (low.size() > 4 && low.substr(low.size() - 4) == ".npk") out.push_back(dir + "\\" + name);
        }
    } while (FindNextFileW(h, &fd));
    FindClose(h);
}

bool AssetDb::ScanOne(const std::string& path) {
    FILE* f = OpenU8(path, L"rb");
    if (!f) return false;
    uint8_t hdr[0x1C];
    if (fread(hdr, 1, sizeof(hdr), f) != sizeof(hdr)) { fclose(f); return false; }
    fclose(f);
    if (memcmp(hdr, "NeoplePack_Bill", 15) != 0) return false;
    uint32_t count = 0, dataStart = 0, firstSize = 0;
    memcpy(&count, hdr + 0x10, 4);
    memcpy(&dataStart, hdr + 0x14, 4);
    memcpy(&firstSize, hdr + 0x18, 4);
    if (count == 0 || count > 200000) return false;
    std::vector<uint8_t> table((size_t)count * 264);
    FILE* g = OpenU8(path, L"rb");
    if (!g) return false;
    if (fseek(g, 0x1C, SEEK_SET) != 0 || fread(table.data(), 1, table.size(), g) != table.size()) {
        fclose(g);
        return false;
    }
    fclose(g);
    std::vector<NpkEntry> list;
    list.reserve(count);
    uint32_t prevOff = dataStart, prevSize = firstSize;
    for (uint32_t i = 0; i < count; ++i) {
        const uint8_t* rec = table.data() + (size_t)i * 264;
        NpkEntry e;
        e.name = DecodeName(rec);
        e.off = prevOff;
        e.size = prevSize;
        list.push_back(e);
        memcpy(&prevOff, rec + 0x100, 4);
        memcpy(&prevSize, rec + 0x104, 4);
    }
    int32_t packIndex = (int32_t)paths_.size();
    paths_.push_back(path);
    entries_.push_back(std::move(list));
    for (size_t i = 0; i < entries_.back().size(); ++i) {
        const std::string& nm = entries_.back()[i].name;
        std::string key = Lower(nm);
        if (byName_.find(key) == byName_.end()) {
            byName_[key] = (int32_t)ids_.size();
            ids_.push_back({packIndex, (int32_t)i});
        }
    }
    return true;
}

bool AssetDb::Build(const std::vector<std::string>& packDirs, const std::string& cachePath,
                    void (*log)(const char* fmt, ...)) {
    if (!cachePath.empty() && LoadCache(cachePath)) {
        if (log) log("assetdb: cache hit packs=%zu imgs=%zu", PackCount(), EntryCount());
        return true;
    }
    std::vector<std::string> packs;
    for (const auto& d : packDirs) ListNpk(d, packs);
    std::sort(packs.begin(), packs.end());
    DWORD t0 = GetTickCount();
    size_t ok = 0;
    for (const auto& p : packs) {
        if (ScanOne(p)) ++ok;
    }
    if (log)
        log("assetdb: scan packs=%zu ok=%zu imgs=%zu %.1fs", packs.size(), ok, EntryCount(),
            (GetTickCount() - t0) / 1000.0);
    if (!cachePath.empty()) SaveCache(cachePath);
    return EntryCount() > 0;
}

int AssetDb::Find(const std::string& imgName) const {
    std::string k = Lower(imgName);
    auto it = byName_.find(k);
    if (it != byName_.end()) return it->second;
    // 容错：.til 里写 Map/xxx.img，NPK 里常是 sprite/map/xxx.img
    it = byName_.find("sprite/" + k);
    if (it != byName_.end()) return it->second;
    return -1;
}

bool AssetDb::Read(int id, std::vector<uint8_t>& out) const {
    if (id < 0 || (size_t)id >= ids_.size()) return false;
    const Id& ref = ids_[(size_t)id];
    const NpkEntry& e = entries_[(size_t)ref.pack][(size_t)ref.entry];
    FILE* f = OpenU8(paths_[(size_t)ref.pack], L"rb");
    if (!f) return false;
    if (fseek(f, (long)e.off, SEEK_SET) != 0) { fclose(f); return false; }
    out.resize(e.size);
    size_t got = fread(out.data(), 1, out.size(), f);
    fclose(f);
    if (got != out.size()) { out.clear(); return false; }
    return true;
}

std::string AssetDb::Name(int id) const {
    if (id < 0 || (size_t)id >= ids_.size()) return std::string();
    const Id& ref = ids_[(size_t)id];
    return entries_[(size_t)ref.pack][(size_t)ref.entry].name;
}

std::string AssetDb::PackPath(int id) const {
    if (id < 0 || (size_t)id >= ids_.size()) return std::string();
    return paths_[(size_t)ids_[(size_t)id].pack];
}

// 缓存格式： "ADB1" | u32 packCount | 每 pack: u32 pathLen, path, u32 entryCount,
//            每条: u32 nameLen, name, u32 off, u32 size
bool AssetDb::SaveCache(const std::string& cachePath) const {
    FILE* f = OpenU8(cachePath, L"wb");
    if (!f) return false;
    fwrite("ADB1", 1, 4, f);
    uint32_t pc = (uint32_t)paths_.size();
    fwrite(&pc, 4, 1, f);
    for (size_t i = 0; i < paths_.size(); ++i) {
        uint32_t pl = (uint32_t)paths_[i].size();
        fwrite(&pl, 4, 1, f);
        fwrite(paths_[i].data(), 1, pl, f);
        uint32_t ec = (uint32_t)entries_[i].size();
        fwrite(&ec, 4, 1, f);
        for (const auto& e : entries_[i]) {
            uint32_t nl = (uint32_t)e.name.size();
            fwrite(&nl, 4, 1, f);
            fwrite(e.name.data(), 1, nl, f);
            fwrite(&e.off, 4, 1, f);
            fwrite(&e.size, 4, 1, f);
        }
    }
    fclose(f);
    return true;
}

bool AssetDb::LoadCache(const std::string& cachePath) {
    FILE* f = OpenU8(cachePath, L"rb");
    if (!f) return false;
    char magic[4] = {};
    uint32_t pc = 0;
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "ADB1", 4) != 0 ||
        fread(&pc, 4, 1, f) != 1 || pc == 0 || pc > 5000) {
        fclose(f);
        return false;
    }
    paths_.clear(); entries_.clear(); ids_.clear(); byName_.clear();
    for (uint32_t i = 0; i < pc; ++i) {
        uint32_t pl = 0;
        if (fread(&pl, 4, 1, f) != 1 || pl > 4096) { fclose(f); return false; }
        std::string path((size_t)pl, '\0');
        if (fread(&path[0], 1, pl, f) != pl) { fclose(f); return false; }
        uint32_t ec = 0;
        if (fread(&ec, 4, 1, f) != 1 || ec > 500000) { fclose(f); return false; }
        std::vector<NpkEntry> list((size_t)ec);
        for (uint32_t j = 0; j < ec; ++j) {
            uint32_t nl = 0;
            if (fread(&nl, 4, 1, f) != 1 || nl > 4096) { fclose(f); return false; }
            std::string nm((size_t)nl, '\0');
            if (fread(&nm[0], 1, nl, f) != nl) { fclose(f); return false; }
            uint32_t off = 0, sz = 0;
            if (fread(&off, 4, 1, f) != 1 || fread(&sz, 4, 1, f) != 1) { fclose(f); return false; }
            list[j].name = std::move(nm);
            list[j].off = off;
            list[j].size = sz;
        }
        paths_.push_back(std::move(path));
        entries_.push_back(std::move(list));
        int32_t packIndex = (int32_t)(paths_.size() - 1);
        for (size_t k = 0; k < entries_.back().size(); ++k) {
            std::string key = Lower(entries_.back()[k].name);
            if (byName_.find(key) == byName_.end()) {
                byName_[key] = (int32_t)ids_.size();
                ids_.push_back({packIndex, (int32_t)k});
            }
        }
    }
    fclose(f);
    return EntryCount() > 0;
}
