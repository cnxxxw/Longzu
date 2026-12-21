"""24 fps shot assembly, cue remap and offline editorial report."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

FPS = 24
SCENES = "scene plan_frames sets"
SHOTS = "scene shot frames board lens_mm sensor_mm cam_from cam_to look_from look_to"
CUES = "cue kind plan_in plan_out"


def read(path, fields):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != fields.split():
            raise ValueError(f"{path.name} 表头应为 {fields}")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} 第 {rows.line_num} 行列数错误")
            yield row


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_camera(row):
    tag = row["shot"]
    values = [row[k] for k in SHOTS.split()[4:]]
    if row["board"] == "black":
        require(not any(values), f"{tag} 黑场带机位")
        return
    for v in values[:2]:
        require(re.fullmatch(r"\d+(?:\.\d+)?", v) and 0 < float(v) < 10000, f"{tag} 镜头参数")
    vectors = []
    for v in values[2:]:
        parts = v.split()
        require(len(parts) == 3 and all(re.fullmatch(r"-?\d+(?:\.\d+)?", x)
                                        and math.isfinite(float(x)) for x in parts), f"{tag} 坐标")
        vectors.append(tuple(map(float, parts)))
    for i in (0, 1):
        require(vectors[i] != vectors[i+2], f"{tag} 视点与相机重合")


def assemble(folder):
    scenes = {}
    p = 0
    for row in read(folder / "scenes.csv", SCENES):
        key, n = row["scene"], int(row["plan_frames"])
        require(re.fullmatch(r"\d\d-\d\d", key) and key not in scenes and n > 0, f"场号或时长错误 {key}")
        require(re.fullmatch(r"SET\d+( SET\d+)*", row["sets"]), f"{key} 布景编号")
        scenes[key] = dict(scene=key, sets=row["sets"], plan_in=p, plan_out=p+n, shots=0)
        p += n
    require(scenes, "分场表为空")
    shots, seen = [], set()
    order = list(scenes)
    j, idx = 0, -1
    for row in read(folder / "shots.csv", SHOTS):
        key, tag, n = row["scene"], row["shot"], int(row["frames"])
        require(key in scenes and n > 0, f"{tag} 场号或帧数错误")
        require(re.fullmatch(key + r"-SH\d{3,4}", tag) and tag not in seen, f"镜号重复或格式错误 {tag}")
        seen.add(tag)
        require(row["board"] in ("preview", "black", "matched", "reference", "missing"), f"{tag} 分镜状态")
        check_camera(row)
        sc = scenes[key]
        if idx < 0 or key != order[idx]:
            idx += 1
            require(idx < len(order) and order[idx] == key, f"{tag} 缺场或乱序")
            sc["join_in"] = j
        shots.append(dict(row, frames=n, join_in=j, join_out=j+n))
        j += n
        sc["shots"] += 1
        sc["join_out"] = j
        sc["delta"] = j - sc["join_in"] - (sc["plan_out"] - sc["plan_in"])
    require(idx == len(order)-1, "末场缺镜")

    def remap(frame):
        for sc in scenes.values():
            if frame <= sc["plan_out"]:
                num = (frame-sc["plan_in"]) * (sc["join_out"]-sc["join_in"])
                den = sc["plan_out"]-sc["plan_in"]
                return sc["join_in"] + (num + den//2)//den
        raise ValueError("超出计划片长")

    cues, used = [], set()
    for row in read(folder / "cues.csv", CUES):
        a, b = int(row["plan_in"]), int(row["plan_out"])
        tag = row["cue"]
        require(row["kind"] in ("score", "source", "silence"), f"{tag} 声音类型")
        prefix = "S" if row["kind"] == "silence" else "M"
        require(re.fullmatch(prefix + r"\d+", tag) and tag not in used, f"段号错误 {tag}")
        used.add(tag)
        require(0 <= a < b <= p and remap(a) < remap(b), f"{tag} 声音区间无效")
        cues.append(dict(row, plan_in=a, plan_out=b, join_in=remap(a), join_out=remap(b)))
    return dict(fps=FPS, plan=p, joined=j, scenes=list(scenes.values()), shots=shots, cues=cues)


def export(data, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for key in ("scenes", "shots", "cues"):
        rows = data[key]
        with (dest / f"{key}.csv").open("w", encoding="utf-8", newline="") as f:
            fields = list(rows[0]) if rows else CUES.split() + ["join_in", "join_out"]
            writer = csv.DictWriter(f, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    template = Path(__file__).with_name("review.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (dest / "index.html").write_text(template.replace("__DATA__", payload), encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("-o", "--out", type=Path, default=Path("build/report"))
    args = cli.parse_args()
    try:
        require(args.folder.resolve() != args.out.resolve(), "输出目录与输入目录相同")
        data = assemble(args.folder)
        export(data, args.out)
    except (ValueError, OSError) as e:
        cli.error(str(e))
    print(f"{len(data['scenes'])}场 {len(data['shots'])}镜 {len(data['cues'])}段"
          f" 计划{data['plan']}帧 顺接{data['joined']}帧  {args.out / 'index.html'}")
