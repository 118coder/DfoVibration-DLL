// pvf.h — Script.pvf 只读读取（移植自 02-模拟服务端/dnf/pvf.py，格式见 03-解析文档/pvf-runtime.md）
#pragma once
#include <cstdint>
#include <cstdio>
#include <string>
#include <unordered_map>
#include <vector>

class Pvf {
public:
    ~Pvf();
    bool Open(const std::string& path, void (*log)(const char* fmt, ...) = nullptr);
    bool Has(const std::string& name) const;
    // 读出明文（长度 = 索引里的 length）
    bool Read(const std::string& name, std::vector<uint8_t>& out) const;
    std::string Text(const std::string& name) const;
    size_t Count() const { return entries_.size(); }
    const std::string& Path() const { return path_; }

private:
    struct Entry {
        uint32_t offset = 0;
        uint32_t length = 0;
        uint32_t key = 0;
        uint32_t hash = 0;
    };
    static std::string Norm(const std::string& s);
    static uint32_t DecryptWord(uint32_t w, uint32_t key);

    FILE* f_ = nullptr;
    long dataBase_ = 0;
    std::string path_;
    std::unordered_map<std::string, Entry> entries_;
};
