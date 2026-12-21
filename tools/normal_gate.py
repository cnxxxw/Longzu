"""Six-view head normal review. Only pixel comparisons require NumPy."""
import argparse
import json
import statistics
from pathlib import Path

ANGLES = (0, -90, 180, 90, -45, 45)
LIMIT = 5.0
SAMPLE = Path(__file__).resolve().parents[1] / "examples/head19/normals.json"


def angular_error(predicted, reference, valid):
    """Compare signed XYZ normals in a fixed common camera space, one mean per view."""
    import numpy as np

    x = np.asarray(predicted, dtype=np.float64)
    y = np.asarray(reference, dtype=np.float64)
    mask = np.asarray(valid)
    if (x.shape != y.shape or x.ndim != 4 or x.shape[0] != 6 or x.shape[-1] != 3
            or mask.shape != x.shape[:-1] or mask.dtype != np.bool_):
        raise ValueError("需要六张同分辨率的 XYZ 法线和布尔掩码")

    def unit(v):
        length = np.linalg.norm(v, axis=-1, keepdims=True)
        if not np.isfinite(length).all() or np.any(length < 1e-8):
            raise ValueError("固定验收区内有缺失或无效法线")
        return v / length

    result = []
    for im, ref, region in zip(x, y, mask):
        if not region.any():
            raise ValueError("某个方向没有有效像素")
        dots = np.sum(unit(im[region]) * unit(ref[region]), axis=-1)
        result.append(float(np.degrees(np.arccos(np.clip(dots, -1, 1))).mean()))
    return result


def check(views, angles, counts, style="待审", reference="SOAP预测", split="未划分"):
    """Aggregate six equal-weight views. Review and provenance are supplied by the caller."""
    if (len(views) != 6 or len(angles) != 6 or len(counts) != 6
            or any(type(v) not in (int, float) for v in views)
            or set(views) != set(ANGLES)):
        raise ValueError("需提供六个不同的指定视角和对应记录")
    if any(type(a) not in (int, float) or not 0 <= a <= 180 for a in angles):
        raise ValueError("每个视角的平均夹角应在0°至180°内")
    if any(type(n) is not int or n <= 0 for n in counts):
        raise ValueError("有效像素数应为正整数")
    mean = statistics.fmean(angles)
    worst = max(range(6), key=angles.__getitem__)
    return {
        "mean_deg": mean,
        "worst_view": views[worst],
        "worst_deg": angles[worst],
        "pass_angle": mean < LIMIT,
        "style": style,
        "reference": reference,
        "split": split,
        "pass_independent_validation": (
            mean < LIMIT and style == "通过" and reference == "已审独立高模"
            and split in ("验证", "测试")
        ),
    }


def evaluate(data):
    if "angles" in data:
        return check(data["views"], data["angles"], data["common_pixels"],
                     data.get("style", "待审"), data.get("reference", "未确认"),
                     data.get("split", "未划分"))
    # Historical comparisons share the intersection mask and the same predicted target.
    return {k: check(data["views"], data[k], data["common_pixels"])
            for k in ("v007", "sculpt", "fit", "polish")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="复核六视图平均法线夹角与风格验收")
    parser.add_argument("file", nargs="?", type=Path, default=SAMPLE)
    args = parser.parse_args()
    try:
        report = evaluate(json.loads(args.file.read_text(encoding="utf-8-sig")))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
