"""把仓库镜头表和 source/ 里的对应表合成 data.js。只用标准库。

python3 docs/gallery/build.py          重建
python3 docs/gallery/build.py --check  只核对 data.js 是否最新
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC, CAM = HERE / "source", ROOT / "docs/camera"
# 证据由强到弱。后三种表示人不在画面里或只在相片里。
KINDS = ["排戏表", "指定", "点名", "对白", "推定", "相片", "画外", "提及"]
HEAD_NOTE = "主要人物的头没有按设定转动，待换人时重渲"    # 进度表写了这句，播放处也提示
NEGATIVE = ("原画未见", "未见明确")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [dict(r, _n=i) for i, r in enumerate(csv.DictReader(f), 2)]


def split(text):
    return [x for x in re.split(r"[;,、]", text) if x]


def expand(text, shots):
    """SH010,SH030 或 SH010-SH060，或带场号的完整镜号。"""
    if not text:
        return set()
    if re.fullmatch(r"SH\d+-SH\d+", text):
        a, b = text.split("-")
        return {s for s in shots if a <= s[6:] <= b}
    out = set()
    for x in split(text):
        hit = {s for s in shots if s == x or s[6:] == x}
        if not hit:
            raise ValueError("镜号不存在 " + x)
        out |= hit
    return out


def build():
    table = read(CAM / "751镜接续表.csv")
    progress = read(CAM / "47场灰模进度.csv")
    looks_csv = read(CAM / "32套预演角色.csv")
    speakers = {r["镜号"]: r for r in read(SRC / "对白说话人.csv")}
    film = [r["shot"] for r in read(ROOT / "examples/film/shots.csv")]
    if film != [r["镜号"] for r in table]:
        raise ValueError("751镜接续表与 examples/film/shots.csv 的镜号不一致")

    shots, by_scene = {}, defaultdict(list)
    for r in table:
        sid = r["镜号"]
        by_scene[r["场号"]].append(sid)
        shots[sid] = {
            "id": sid, "sc": r["场号"], "sets": split(r["布景"]), "act": r["动作或焦点"],
            "chk": r["衔接检查"], "size": r["设计景别"], "lens": r["设计焦距mm"], "move": r["设计运镜"],
            "tc": r["顺接入点"], "at": int(r["场内起帧"] or 0), "len": int(r["镜长帧"]), "st": r["进度"], "board": r["线稿"],
            "row": r["_n"], "ev": defaultdict(list), "props": []}

    # 造型与群演
    looks = [{"id": "19", "name": "昂热", "look": "老年，校长下午茶", "h": "", "src": "docs/next-steps.md 第12行，单列，不计入32套"}]
    looks += [{"id": r["造型号"], "name": r["角色"], "look": r["造型"], "h": r["预演高度米"],
               "hn": r["比例依据"], "src": f"docs/camera/32套预演角色.csv 第{r['_n']}行"} for r in looks_csv]
    looks.sort(key=lambda x: x["id"])
    crowds = [{"id": r["编号"], "name": r["名称"], "look": r["说明"], "src": r["来源"]} for r in read(SRC / "群演.csv")]
    people = {x["id"]: x for x in looks + crowds}

    # 出场
    for r in read(SRC / "出场.csv"):
        who, scene = r["造型号"], r["场号"]
        if who not in people or scene not in by_scene:
            raise ValueError(f"出场.csv 第{r['_n']}行编号有误")
        pool = by_scene[scene]
        limit = expand(r["限定镜号"], pool)
        if r["方式"] == "点名":
            skip = expand(r["排除镜号"], pool)
            for sid in pool:
                s = shots[sid]
                if sid in skip or (limit and sid not in limit):
                    continue
                if re.search(r["点名词"], s["act"] + "\n" + s["chk"]):
                    s["ev"][who].append(["点名", r["说明"]])
                sp = speakers.get(sid)
                if sp and r["对白表说话人"] and any(re.sub("（(?!画外).*", "", n) == r["对白表说话人"] for n in sp["说话人"].split(";")):
                    s["ev"][who].append(["对白", r["说明"]])
        else:
            for sid in limit:
                shots[sid]["ev"][who].append([r["方式"], r["说明"]])

    # 道具
    props = []
    for r in read(SRC / "道具.csv"):
        p = {"id": r["编号"], "name": r["名称"], "cat": r["分类"], "users": split(r["使用造型"]), "src": r["来源"], "note": r["说明"]}
        if not all(u in people for u in p["users"]):
            raise ValueError("道具.csv 使用造型有误 " + p["id"])
        scenes = r["限定场次"].split()
        hit = {sid for sc in scenes for sid in by_scene[sc]
               if re.search(r["匹配词"], shots[sid]["act"] + "\n" + shots[sid]["chk"])}
        extra = {x for x in split(r["补充镜号"])}
        if extra - set(shots):
            raise ValueError("道具.csv 补充镜号有误 " + p["id"])
        for sid in sorted(hit | extra):
            shots[sid]["props"].append(p["id"])
        p["ex"] = sorted(extra - hit)
        props.append(p)
    pname = {p["name"]: p["id"] for p in props}

    # 服化道条目，同名合并，便于反查
    items, order = {}, []
    rows = defaultdict(list)
    for r in read(SRC / "造型服化道.csv"):
        if r["造型号"] not in people:
            raise ValueError("造型服化道.csv 造型号有误")
        ref = ""
        if r["名称"] in pname:
            ref = "prop:" + pname[r["名称"]]
        elif r["状态"] != "待补" and not r["名称"].startswith(NEGATIVE):
            key = (r["类别"], r["部位"], r["名称"])
            if key not in items:
                items[key] = {"id": f"I{len(items) + 1:03d}", "cat": key[0], "part": key[1], "name": key[2], "users": []}
                order.append(key)
            if r["造型号"] not in items[key]["users"]:
                items[key]["users"].append(r["造型号"])
            ref = "item:" + items[key]["id"]
        rows[r["造型号"]].append([r["类别"], r["部位"], r["名称"], r["状态"], r["来源"], ref])
    for k, x in people.items():
        x["rows"] = rows[k]

    # 图片
    images, owns = {}, defaultdict(list)
    for r in read(SRC / "图片.csv"):
        images[r["图号"]] = {"v": r["版本"], "s": r["状态"], "src": r["来源"]}
        owns[r["归属"]].append([r["图号"], r["说明"]])
    sets = [{"id": r["编号"], "name": r["名称"], "space": r["空间与状态"], "props": r["道具与可动件"],
             "src": r["来源"], "st": r["状态"]} for r in read(SRC / "布景.csv")]
    for kind, xs in (("look", looks), ("crowd", crowds), ("prop", props), ("set", sets)):
        for x in xs:
            x["img"] = owns.pop(f"{kind}:{x['id']}", [])

    lights = read(SRC / "打光色值.csv")
    if {r["场号"] for r in lights} != set(by_scene) or not {r["镜号"] for r in lights} <= set(shots):
        raise ValueError("打光色值.csv 场号或镜号有误")
    scenes = [{"id": r["场号"], "ch": r["章节"], "sets": split(r["布景"]), "place": r["场地"], "st": r["进度"],
               "chk": r["场内核对"], "row": r["_n"], "n": len(by_scene[r["场号"]])} for r in progress]
    for s in scenes:    # 单场灰模预览，有文件才给入口
        if (CAM / "preview" / (s["id"] + ".mp4")).exists():
            s["mp4"] = 1
            if HEAD_NOTE in s["chk"]:
                s["mn"] = HEAD_NOTE
        s["img"] = owns.pop("scene:" + s["id"], [])
        s["lit"] = [[r["镜号"], r["时间"], r["主光方向"], r["其余光线"],
                     [[n, r[n]] for n in ("受光最亮", "暗部", "最暗", "天空或环境")] + [x.split(":") for x in r["主色"].split()],
                     r["色值来源"], r["状态"], r["灯位依据"]] for r in lights if r["场号"] == s["id"]]
    if owns:
        raise ValueError("图片.csv 归属有误 " + ",".join(owns))
    if any(int(r["镜数"]) != len(by_scene[r["场号"]]) for r in progress):
        raise ValueError("47场灰模进度与镜头表镜数不一致")

    out = []
    for s in shots.values():
        cast = []
        for who, ev in s.pop("ev").items():
            ev.sort(key=lambda e: KINDS.index(e[0]))
            notes = []
            for _, n in ev:
                if n and n not in notes:
                    notes.append(n)
            cast.append([who, ev[0][0], "；".join(notes)])
        s["cast"] = sorted(cast, key=lambda c: (KINDS.index(c[1]), c[0]))
        if s["id"] in speakers:
            s["sp"] = [speakers[s["id"]]["说话人"], int(speakers[s["id"]]["逐镜设计_v001行号"])]
        out.append(s)

    conflicts = [{"id": r["编号"], "refs": split(r["对象"]), "text": r["内容"], "src": r["依据"], "todo": r["建议"]}
                 for r in read(SRC / "矛盾.csv")]
    gaps = [[k, r[0], r[1], r[4]] for k, x in people.items() for r in x["rows"] if r[3] == "待补"]
    visible = [c for c in KINDS if c not in ("画外", "提及")]
    seen = {c[0] for s in out for c in s["cast"] if c[1] in visible}
    stats = {
        "造型": len(looks) - 1, "场次": len(scenes), "镜头": len(out), "布景": len(sets), "道具": len(props),
        "服化道条目": len(items), "图片": len(images), "矛盾": len(conflicts),
        "待补_服化": len(gaps), "待补_道具图": sum(not p["img"] for p in props),
        "待补_未见出场造型": [x["id"] for x in looks + crowds if x["id"] not in seen],
        "未标人物的镜头": sum(not s["cast"] for s in out),
        "依据": dict(Counter(c[1] for s in out for c in s["cast"]))}
    return {"stats": stats, "looks": looks, "crowds": crowds, "props": props, "sets": sets, "scenes": scenes,
            "shots": out, "items": [items[k] for k in order], "conflicts": conflicts, "gaps": gaps, "images": images}


def render():
    return "window.GALLERY = " + json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    text, target = render(), HERE / "data.js"
    if "--check" in sys.argv:
        if target.read_text(encoding="utf-8") != text:
            raise SystemExit("data.js 已过期，请重跑 build.py")
    else:
        target.write_text(text, encoding="utf-8")
    print(json.dumps(build()["stats"], ensure_ascii=False))
