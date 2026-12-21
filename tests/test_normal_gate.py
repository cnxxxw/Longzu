import json
import unittest

from tools.normal_gate import ANGLES, SAMPLE, angular_error, check, evaluate

try:
    import numpy as np
except ImportError:
    np = None


class TestNormals(unittest.TestCase):
    def test_head19(self):
        report = evaluate(json.loads(SAMPLE.read_text(encoding="utf-8")))
        for name, value in zip(("v007", "sculpt", "fit", "polish"),
                               (14.4526, 15.2944, 10.6944, 14.1405)):
            self.assertAlmostEqual(report[name]["mean_deg"], value, places=4)
            self.assertFalse(report[name]["pass_independent_validation"])
        self.assertEqual(report["fit"]["worst_view"], -90)

    def test_equal_weight_and_strict_limit(self):
        r = check(ANGLES, [0, 0, 0, 0, 0, 30], [9999, 1, 1, 1, 1, 1])
        self.assertEqual(r["mean_deg"], 5)
        self.assertFalse(r["pass_angle"])
        self.assertTrue(check(ANGLES, [4.9999] * 6, [1] * 6)["pass_angle"])

    def test_independent_review(self):
        data = dict(views=ANGLES, angles=[4] * 6, common_pixels=[1] * 6,
                    style="通过", reference="已审独立高模", split="测试")
        self.assertTrue(evaluate(data)["pass_independent_validation"])
        for change in (dict(style="待审"), dict(reference="SOAP预测"), dict(split="训练")):
            self.assertFalse(evaluate({**data, **change})["pass_independent_validation"])

    def test_bad_input(self):
        for bad in (float("nan"), float("inf"), True, -0.1, 181):
            with self.assertRaises(ValueError):
                check(ANGLES, [bad] * 6, [1] * 6)
        for views, counts in ((ANGLES[:-1], [1] * 6), ([0] * 6, [1] * 6),
                              (ANGLES, [0] * 6), (ANGLES, [True] * 6)):
            with self.assertRaises(ValueError):
                check(views, [1] * 6, counts)

    @unittest.skipUnless(np is not None, "像素级复核需要 NumPy")
    def test_pixels(self):
        x = np.zeros((6, 1, 2, 3))
        x[..., 0] = 1
        mask = np.zeros(x.shape[:-1], bool)
        mask[:, :, 0] = True
        y = np.zeros_like(x)
        theta = np.radians([0, 1, 3, 5, 9, 180])
        y[:, 0, 0, 0] = np.cos(theta)
        y[:, 0, 0, 1] = np.sin(theta)
        np.testing.assert_allclose(angular_error(x, y, mask), np.degrees(theta), atol=1e-6)
        with self.assertRaises(ValueError):
            angular_error(x, y, ~mask)
        mask[3] = False
        with self.assertRaises(ValueError):
            angular_error(x, y, mask)
