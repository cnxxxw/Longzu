import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "docs/gallery"
sys.path.insert(0, str(HOME))
import build  # noqa: E402


class TestGallery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build()

    def test_totals(self):
        d = self.data
        with open(ROOT / "docs/camera/32套预演角色.csv", encoding="utf-8-sig", newline="") as f:
            want = {r["造型号"] for r in csv.DictReader(f)}
        self.assertEqual(len(want), 32)
        self.assertEqual({x["id"] for x in d["looks"]}, want | {"19"})
        self.assertEqual((len(d["scenes"]), len(d["shots"]), len(d["sets"])), (47, 751, 16))
        self.assertEqual(sum(s["n"] for s in d["scenes"]), 751)

    def test_every_look_is_complete(self):
        for x in self.data["looks"]:
            self.assertTrue(x["img"], x["id"])
            self.assertLessEqual({"服装", "化妆发型"}, {r[0] for r in x["rows"]}, x["id"])
        for r in (r for x in self.data["looks"] + self.data["crowds"] for r in x["rows"]):
            self.assertTrue(r[4], "缺来源 " + r[2])
        for x in self.data["props"] + self.data["sets"] + self.data["conflicts"]:
            self.assertTrue(x["src"], x["id"])

    def test_every_scene_has_lighting(self):
        for s in self.data["scenes"]:
            self.assertTrue(s["lit"], s["id"])
            for row in s["lit"]:
                self.assertTrue(all(row[1:4]) and row[5] and row[6] and row[7], row[0])
                self.assertGreaterEqual(len(row[4]), 8, row[0])
                self.assertTrue(all(re.fullmatch(r"#[0-9A-F]{6}", c) for _, c in row[4]), row[0])

    def test_references(self):
        d = self.data
        ids = {k + ":" + x["id"] for k, n in (("look", "looks"), ("crowd", "crowds"), ("prop", "props"),
               ("item", "items"), ("set", "sets"), ("scene", "scenes"), ("shot", "shots")) for x in d[n]}
        for c in d["conflicts"]:
            self.assertLessEqual(set(c["refs"]), ids, c["id"])
        for s in d["shots"]:
            self.assertLessEqual({"set:" + x for x in s["sets"]}, ids)

    def test_data_js_is_current(self):
        self.assertEqual((HOME / "data.js").read_text(encoding="utf-8"), build.render())

    def test_images(self):
        want = set(self.data["images"])
        total = 0
        for size in "ls":
            files = list((HOME / "img" / size).glob("*.webp"))
            self.assertEqual({p.stem for p in files}, want)
            for p in files:
                blob = p.read_bytes()
                total += len(blob)
                self.assertFalse(b"EXIF" in blob[:64] or b"XMP " in blob[-4096:], p.name)
        self.assertLess(total, 40e6)

    def test_previews(self):
        files = {p.stem: p for p in (ROOT / "docs/camera/preview").glob("*.mp4")}
        self.assertEqual({s["id"] for s in self.data["scenes"] if s.get("mp4")}, set(files))
        for p in files.values():
            self.assertLess(p.stat().st_size, 10e6, p.name)

    def test_offline_and_private(self):
        for p in HOME.rglob("*"):
            if p.suffix in {".html", ".js", ".csv", ".md", ".py"}:
                text = p.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"/Users/|/root/|/home/|[\w.]+@[\w.]+\.\w|\b\d{1,3}(\.\d{1,3}){3}\b", text), p.name)
        for name in ("index.html", "app.js"):
            self.assertNotRegex((HOME / name).read_text(encoding="utf-8"), r"https?://|fetch\(")


if __name__ == "__main__":
    unittest.main()
