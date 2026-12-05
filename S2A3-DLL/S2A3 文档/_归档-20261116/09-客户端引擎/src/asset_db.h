// asset_db.h — 多 NPK 资产库：把 ImagePacks* 里所有 NPK 的索引汇总成 img名 -> (pack, entry)
#pragma once
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

#include "asset.h"

class AssetDb {
public:
    // packDirs: 形如 {...\ImagePacks, ...\ImagePacks2, ...\ImagePacks4}
    bool Build(const std::vector<std::string>& packDirs, const std::string& cachePath,
               void (*log)(const char* fmt, ...));
    int Find(const std::string& imgName) const;          // 返回全局 asset id，-1 未找到
    bool Read(int id, std::vector<uint8_t>& out) const;  // 读出该 IMG 的原始字节
    std::string Name(int id) const;
    std::string PackPath(int id) const;
    size_t PackCount() const { return paths_.size(); }
    size_t EntryCount() const { return ids_.size(); }

private:
    struct Id { int32_t pack; int32_t entry; };
    bool LoadCache(const std::string& cachePath);
    bool SaveCache(const std::string& cachePath) const;
    bool ScanOne(const std::string& path);

    std::vector<std::string> paths_;
    std::vector<std::vector<NpkEntry>> entries_;
    std::vector<Id> ids_;
    std::unordered_map<std::string, int32_t> byName_;   // 小写名 -> ids_ 下标
};
