"""把原图压成网页用的两档 WebP。需要 Pillow。

python3 docs/gallery/images.py 素材根目录 [另一个根目录 ...]
按 source/图片.csv 逐条查找，前面的根目录优先。已有的图会重做，去掉全部元数据。
"""
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
LARGE, SMALL = 1440, 480


def find(roots, name):
    for root in roots:
        if (root / name).exists():
            return Image.open(root / name).convert("RGB")
    raise SystemExit("缺少原图 " + name)


def make(op, names, roots):
    ims = [find(roots, n) for n in names]
    if op.startswith("crop:"):
        a, b, c, d = map(float, op[5:].split(","))
        w, h = ims[0].size
        return ims[0].crop((int(a * w), int(b * h), int(c * w), int(d * h)))
    if op == "grid":
        sheet = Image.new("RGB", (1024, 1024))
        for n, im in enumerate(ims):
            sheet.paste(im.resize((512, 512), Image.LANCZOS), (n % 2 * 512, n // 2 * 512))
        return sheet
    return ims[0]


def job(args):
    row, roots = args
    im = make(row["处理"], row["来源"].split("|"), roots)
    for size, sub, q in ((LARGE, "l", 82), (SMALL, "s", 76)):
        t = im.copy()
        t.thumbnail((size, size), Image.LANCZOS)
        t.info.clear()
        t.save(HERE / f"img/{sub}/{row['图号']}.webp", quality=q, method=6)


def main():
    roots = [Path(a) for a in sys.argv[1:]]
    if not roots:
        raise SystemExit(__doc__)
    for sub in "ls":
        (HERE / "img" / sub).mkdir(parents=True, exist_ok=True)
    with open(HERE / "source/图片.csv", encoding="utf-8-sig", newline="") as f:
        rows = {r["图号"]: r for r in csv.DictReader(f)}
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        list(pool.map(job, [(r, roots) for r in rows.values()], chunksize=4))
    extra = [p.name for p in HERE.glob("img/*/*.webp") if p.stem not in rows]
    if extra:
        print("表里没有、可删除的旧图：" + "、".join(sorted(set(extra))))
    size = sum(p.stat().st_size for p in HERE.glob("img/*/*.webp"))
    print(f"{len(rows)} 张图，两档共 {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
