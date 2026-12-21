"""Extract only fields used by the public timing and camera workflow."""
import argparse
import csv
from pathlib import Path


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def frame(tc):
    h, m, s = map(int, tc.split(":"))
    return ((h * 60 + m) * 60 + s) * 24


def extract(plan, sets, preview, design, music, dest):
    locations = {r["场号"]: r["场景编号"].replace("、", " ") for r in rows(sets)}
    scenes = [(r["场号"], int(r["帧数_24fps"]), locations[r["场号"]]) for r in rows(plan)]
    states = {"纯黑": "black", "对应格": "matched", "待补格": "missing", "参考格待补": "reference"}
    shots = []
    for source in (preview, design):
        previous = None
        for r in rows(source):
            a, b = int(r["入点帧_含"]), int(r["出点帧_不含"])
            if (previous is not None and a != previous) or b - a != int(r["帧数_24fps"]):
                raise ValueError(r["镜号"])
            previous = b
            state = states[r["分镜状态"]] if source == design else (
                "preview" if r["焦距mm"] else "black")
            coords = [" ".join(r[k + "XYZ米"].replace("／", "/").replace("/", " ").split())
                      for k in ("机位起点", "机位终点", "视点起点", "视点终点")]
            shots.append((r["场号"], r["镜号"], b-a, state, r["焦距mm"], r["传感器宽度mm"], *coords))
    kinds = {"配乐": "score", "场内音乐": "source", "留白": "silence"}
    cues = [(r["段号"], kinds[r["用途"]], frame(r["入点_时分秒"]), frame(r["出点_时分秒"]))
            for r in rows(music)]
    dest.mkdir(parents=True, exist_ok=False)
    for file, header, data in [
        ("scenes", "scene plan_frames sets", scenes),
        ("shots", "scene shot frames board lens_mm sensor_mm cam_from cam_to look_from look_to", shots),
        ("cues", "cue kind plan_in plan_out", cues),
    ]:
        with (dest / (file + ".csv")).open("x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header.split())
            writer.writerows(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("plan", "sets", "preview", "design", "music", "dest"):
        cli.add_argument(key, type=Path)
    extract(**vars(cli.parse_args()))
