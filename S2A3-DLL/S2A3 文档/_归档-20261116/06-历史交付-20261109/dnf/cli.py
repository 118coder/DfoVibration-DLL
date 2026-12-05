"""Command line interface for the reconstructed DNF client toolkit."""
from __future__ import annotations
import argparse, os, sys, json, glob

from .npk import Npk, is_npk
from .img import Img
from .pvf import Pvf
from .client import Client, PACK_DIRS


def _client(args) -> Client:
    return Client(args.root)


# --------------------------------------------------------------------------- #
def cmd_info(args):
    c = _client(args)
    print(f"client root : {c.root}")
    print(f"assets      : {c.asset_count:,} (across NPK packages)")
    print(f"packages    : {len(c.pack_files)}")
    if c.pvf:
        print()
        print(c.pvf.describe())
    for f in ("DNF.exe", "nengine.dll", "Script.pvf"):
        p = os.path.join(c.root, f)
        if os.path.exists(p):
            print(f"  {f:16} {os.path.getsize(p):>13,} bytes")


def cmd_list(args):
    c = _client(args)
    names = sorted(c.packs)
    if args.pattern:
        names = c.search(args.pattern, limit=args.limit or 10 ** 9) if args.limit else c.search(args.pattern, 10 ** 9)
    for n in names[: args.limit or len(names)]:
        e = c.resolve(n)
        print(f"{e.size:>10}  {n}")
    print(f"-- {len(names):,} entries", file=sys.stderr)


def cmd_extract(args):
    c = _client(args)
    names = c.search(args.pattern, 10 ** 9) if args.pattern else sorted(c.packs)
    n = 0
    for name in names:
        dst = os.path.join(args.out, name.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data = c.read(name)
        if args.png and data.startswith(b"Neople Img File\x00"):
            im = Img(data)
            base = os.path.splitext(dst)[0]
            for i in range(len(im)):
                im.save_png(i, f"{base}_{i:03d}.png", canvas=not args.raw)
            n += len(im)
        else:
            with open(dst, "wb") as f:
                f.write(data)
            n += 1
    print(f"extracted {n} item(s) -> {args.out}")


def cmd_png(args):
    c = _client(args)
    im = c.img(args.asset)
    print(f"{args.asset}: {len(im)} sprites, version {im.version}")
    os.makedirs(args.out, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.asset))[0]
    for i in range(len(im)):
        s = im.sprites[i]
        im.save_png(i, os.path.join(args.out, f"{base}_{i:03d}.png"), canvas=not args.raw)
        if i < 12:
            print(f"  [{i:3}] {s.fmt:9} {s.width}x{s.height} @({s.x},{s.y}) canvas {s.canvas_w}x{s.canvas_h}")


def cmd_imginfo(args):
    c = _client(args)
    im = c.img(args.asset)
    d = {"asset": args.asset, "version": im.version, "count": len(im), "sprites": []}
    for i, s in enumerate(im.sprites):
        d["sprites"].append(dict(index=i, format=s.fmt, width=s.width, height=s.height,
                                 x=s.x, y=s.y, canvas=[s.canvas_w, s.canvas_h],
                                 length=s.length, raw_len=len(s.raw)))
    print(json.dumps(d, indent=1)[: args.max * 1024 if args.max else None])


def cmd_pvf(args):
    p = Pvf(args.path)
    print(p.describe())
    body = p.read_body(64)
    print("body head:", body.hex(" "))


def cmd_index(args):
    """Write a full asset index (jsonl) of the installation."""
    c = _client(args)
    with open(args.out, "w", encoding="utf-8") as f:
        for name in sorted(c.packs):
            e = c.resolve(name)
            f.write(json.dumps({"name": name, "pack": os.path.basename(c.packs[name]),
                                "offset": e.offset, "size": e.size}) + "\n")
    print(f"wrote {c.asset_count:,} entries -> {args.out}")


# --------------------------------------------------------------------------- #
def build_parser():
    p = argparse.ArgumentParser(prog="dnf-tool", description="DNF client asset toolkit (reconstructed)")
    p.add_argument("--root", default=os.environ.get("DNF_ROOT", "."),
                   help="client installation root (dir containing ImagePacks2/Script.pvf)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", help="show client/package summary")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("list", help="list assets")
    s.add_argument("pattern", nargs="?")
    s.add_argument("--limit", type=int, default=200)
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("extract", help="extract assets (optionally to PNG)")
    s.add_argument("pattern", nargs="?")
    s.add_argument("-o", "--out", default="extracted")
    s.add_argument("--png", action="store_true", help="decode .img sprites to PNG")
    s.add_argument("--raw", action="store_true", help="PNG without canvas padding")
    s.set_defaults(func=cmd_extract)

    s = sub.add_parser("png", help="render one .img to PNG frames")
    s.add_argument("asset")
    s.add_argument("-o", "--out", default="png")
    s.add_argument("--raw", action="store_true")
    s.set_defaults(func=cmd_png)

    s = sub.add_parser("imginfo", help="dump sprite table of one .img")
    s.add_argument("asset")
    s.add_argument("--max", type=int, default=8, help="max KiB of json (0=all)")
    s.set_defaults(func=cmd_imginfo)

    s = sub.add_parser("pvf", help="inspect Script.pvf header")
    s.add_argument("path")
    s.set_defaults(func=cmd_pvf)

    s = sub.add_parser("index", help="write full asset index jsonl")
    s.add_argument("-o", "--out", default="asset_index.jsonl")
    s.set_defaults(func=cmd_index)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
