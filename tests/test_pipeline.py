import csv
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Obj

from pipeline import assemble, export
from tools.asset_check import signature
from tools.cameras import load, poses
from tools.extract import frame

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "examples/film"
DEMO = ROOT / "examples/demo"


class TestPipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        for f in DEMO.glob("*.csv"):
            (self.tmp / f.name).write_bytes(f.read_bytes())

    def change(self, old, new, file="shots"):
        f = self.tmp / (file + ".csv")
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new, 1), encoding="utf-8")
        with self.assertRaises(ValueError):
            assemble(self.tmp)

    def test_demo(self):
        d = assemble(DEMO)
        self.assertEqual((d["plan"], d["joined"]), (192, 216))
        self.assertEqual([(r["join_in"], r["join_out"]) for r in d["cues"]], [(0, 58), (58, 216)])

    def test_film(self):
        d = assemble(FILM)
        self.assertEqual((len(d["scenes"]), len(d["shots"]), len(d["cues"])), (47, 751, 33))
        self.assertEqual((d["plan"], d["joined"]), (79200, 80760))
        self.assertEqual(sum(r["shots"] for r in d["scenes"][:8]), 71)
        self.assertEqual((d["scenes"][8]["plan_in"], d["scenes"][8]["join_in"]), (7512, 9072))
        self.assertEqual(d["cues"][3]["join_in"], 9072)
        self.assertEqual(sum(c["plan_out"]-c["plan_in"] for c in d["cues"] if c["kind"] != "silence"), 1077*24)
        self.assertEqual(d["cues"][-1]["join_out"], 80760)
        self.assertEqual(frame("00:55:00"), 79200)

    def test_offline_page(self):
        d = assemble(FILM)
        export(d, self.tmp / "out")
        html = (self.tmp / "out/index.html").read_text(encoding="utf-8")
        self.assertEqual(html, (FILM / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(html.split('type="application/json">')[1].split("</script>")[0]), d)

    def test_cameras(self):
        export(assemble(FILM), self.tmp / "out")
        f = self.tmp / "out/shots.csv"
        rows = load(f)
        self.assertEqual(sum(r["board"] == "black" for r in rows), 4)
        self.assertEqual(rows[-1]["end"], 80759)
        self.assertEqual(sum(len(list(poses(r))) for r in rows if r["board"] != "black"), 1494)
        rows = load(f, "01-02")
        self.assertEqual((rows[0]["start"], rows[-1]["end"]), (0, 623))
        r = next(r for r in rows if r["shot"].endswith("SH140"))
        self.assertEqual((r["start"], r["end"]), (177, 209))

    def test_cue_optional(self):
        (self.tmp / "cues.csv").write_text("cue,kind,plan_in,plan_out\n")
        export(assemble(self.tmp), self.tmp / "out")
        with (self.tmp / "out/cues.csv").open() as f:
            self.assertEqual(len(next(csv.reader(f))), 6)

    def test_duplicate(self):
        self.change("01-01-SH030", "01-01-SH020")

    def test_scene_order(self):
        self.change("01-01,01-01-SH010", "01-02,01-02-SH030")

    def test_degenerate_lens(self):
        self.change("40,36", "0,36")

    def test_degenerate_aim(self):
        self.change("1 -4 1.6", "0 0 1")

    def test_outside(self):
        self.change("48,192", "48,193", "cues")

    def test_bad_frame_count(self):
        self.change(",72,matched", ",0,matched")

    def test_body_hash(self):
        mesh = Obj(vertices=[Obj(co=(i, 0, 0)) for i in range(3)], polygons=[Obj(vertices=[0, 1, 2])], shape_keys=None)
        a = signature(mesh)
        mesh.vertices[1].co = (1, 1, 0)
        b = signature(mesh)
        self.assertEqual(a["topology"], b["topology"])
        self.assertNotEqual(a["local_geometry"], b["local_geometry"])
        mesh.polygons[0].vertices.reverse()
        self.assertNotEqual(a["topology"], signature(mesh)["topology"])
