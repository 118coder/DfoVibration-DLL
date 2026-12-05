"""dnf - Dungeon & Fighter (地下城与勇士) client asset toolkit.

Reconstructed from client build 5.3.82.0 (70S2A3, Neople/Tencent).

Modules
    npk   Neople NPK archive container (names xor-encrypted, verified on 120,990 entries)
    img   Neople IMG sprite container (ARGB1555/4444/8888, zlib per sprite)
    pvf   Script.pvf header + documented unknowns
    client  client-level asset resolution across all packages
"""
from .npk import Npk, Entry, KEY as NPK_KEY
from .img import Img, Sprite

__all__ = ["Npk", "Entry", "Img", "Sprite", "NPK_KEY", "open_client"]
__version__ = "1.0"


def open_client(root: str):
    from .client import Client
    return Client(root)
