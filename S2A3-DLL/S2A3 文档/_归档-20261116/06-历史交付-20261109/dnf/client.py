"""dnf.client - resolve assets across every package of an installed client."""
from __future__ import annotations
import os, glob
from typing import Dict, List, Optional

from .npk import Npk, Entry, is_npk
from .img import Img
from .pvf import Pvf, is_pvf

PACK_DIRS = ("ImagePacks", "ImagePacks2", "ImagePacks3", "ImagePacks4", "SoundPacks")


class Client:
    """A DNF client installation rooted at ``root``."""

    def __init__(self, root: str):
        self.root = root
        self.packs: Dict[str, str] = {}      # virtual path -> npk file
        self.pack_files: List[str] = []
        self._open: Dict[str, Npk] = {}
        self.pvf: Optional[Pvf] = None
        self._scan()

    # ------------------------------------------------------------------
    def _scan(self):
        for d in PACK_DIRS:
            p = os.path.join(self.root, d)
            if not os.path.isdir(p):
                continue
            for f in sorted(os.listdir(p)):
                fp = os.path.join(p, f)
                if not is_npk(fp):
                    continue
                try:
                    a = Npk(fp)
                except Exception:
                    continue
                self.pack_files.append(fp)
                for e in a.entries:
                    self.packs[e.name] = fp
                a.close()
        pvf = os.path.join(self.root, "Script.pvf")
        if os.path.isfile(pvf):
            try:
                self.pvf = Pvf(pvf)
            except Exception:
                pass

    # ------------------------------------------------------------------
    @property
    def asset_count(self) -> int:
        return len(self.packs)

    def npk(self, path: str) -> Npk:
        a = self._open.get(path)
        if a is None:
            a = Npk(path)
            self._open[path] = a
        return a

    def resolve(self, name: str) -> Optional[Entry]:
        """Find an asset by exact or case-insensitive virtual path."""
        if name in self.packs:
            a = self.npk(self.packs[name])
            for e in a.entries:
                if e.name == name:
                    return e
        low = name.lower().replace("\\", "/")
        cand = [n for n in self.packs if n.lower() == low]
        if cand:
            n = cand[0]
            a = self.npk(self.packs[n])
            for e in a.entries:
                if e.name == n:
                    return e
        return None

    def read(self, name: str) -> bytes:
        e = self.resolve(name)
        if e is None:
            raise KeyError(name)
        return self.npk(self.packs[e.name]).read(e)

    def img(self, name: str) -> Img:
        return Img(self.read(name))

    def search(self, needle: str, limit: int = 200) -> List[str]:
        n = needle.lower()
        return [k for k in sorted(self.packs) if n in k.lower()][:limit]

    def sounds(self) -> List[str]:
        return sorted(k for k in self.packs if k.endswith(".wav"))

    def sprites(self) -> List[str]:
        return sorted(k for k in self.packs if k.endswith(".img"))

    def close(self):
        for a in self._open.values():
            a.close()
        self._open.clear()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
