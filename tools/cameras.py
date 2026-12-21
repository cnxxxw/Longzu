"""Build a camera-only Blender file, or reopen it to check cuts and endpoints."""
import argparse
import csv
import math
import sys
from pathlib import Path


def load(path, scene_id=None):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if not scene_id or r["scene"] == scene_id]
    if not rows:
        raise ValueError("没有找到镜头")
    origin = prev = int(rows[0]["join_in"])
    for row in rows:
        a, b = int(row["join_in"]), int(row["join_out"])
        if a != prev or b <= a or b-a != int(row["frames"]):
            raise ValueError(row["shot"])
        row["start"], row["end"] = a-origin, b-origin-1
        prev = b
    return rows


def poses(row):
    for suffix, frame in (("from", row["start"]), ("to", row["end"])):
        if suffix == "to" and frame == row["start"]:
            break
        position, look = (tuple(map(float, row[name + suffix].split())) for name in ("cam_", "look_"))
        yield frame, position, look


def build(bpy, rows, path):
    from mathutils import Vector
    if bpy.data.filepath or path.exists() or path.suffix.lower() != ".blend":
        raise ValueError("请用空白会话另存到新的 .blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, rows[-1]["end"]
    scene.render.fps, scene.render.fps_base = 24, 1.0
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    for row in rows:
        tag = row["shot"]
        black = row["board"] == "black"
        mark = scene.timeline_markers.new(("BLACK_" if black else "") + tag, frame=row["start"])
        if black:
            continue
        camera = bpy.data.cameras.new(tag)
        camera.lens = float(row["lens_mm"])
        camera.sensor_fit, camera.sensor_width = "HORIZONTAL", float(row["sensor_mm"])
        obj = bpy.data.objects.new(tag, camera)
        scene.collection.objects.link(obj)
        mark.camera = obj
        if scene.camera is None:
            scene.camera = obj
        obj.rotation_mode = "QUATERNION"
        last = None
        for frame, pos, aim in poses(row):
            direction = Vector(aim) - Vector(pos)
            rot = direction.to_track_quat("-Z", "Y")
            if last is not None and last.dot(rot) < 0:
                rot.negate()
            obj.location, obj.rotation_quaternion = pos, rot
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            camera.dof.focus_distance = direction.length
            camera.keyframe_insert(data_path="dof.focus_distance", frame=frame)
            last = rot
    scene.frame_set(0)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def verify(bpy, rows):
    from mathutils import Vector
    scene = bpy.context.scene
    cuts = {m.frame: m for m in scene.timeline_markers}
    if (scene.render.fps, scene.render.fps_base, scene.frame_start, scene.frame_end,
            len(scene.timeline_markers)) != (24, 1, 0, rows[-1]["end"], len(rows)):
        raise ValueError("帧率、时长或切点数量不符")
    for row in rows:
        marker = cuts[row["start"]]
        tag = row["shot"]
        if row["board"] == "black":
            if marker.camera or marker.name != "BLACK_" + tag:
                raise ValueError(tag)
            continue
        obj = marker.camera
        if not obj or obj.name != tag or not math.isclose(obj.data.lens, float(row["lens_mm"]), abs_tol=.001):
            raise ValueError(tag)
        if not math.isclose(obj.data.sensor_width, float(row["sensor_mm"]), abs_tol=.001):
            raise ValueError(tag)
        for frame, pos, aim in poses(row):
            scene.frame_set(frame)
            axis = obj.rotation_quaternion @ Vector((0, 0, -1))
            if (obj.location - Vector(pos)).length > .0001 or axis.dot((Vector(aim)-Vector(pos)).normalized()) < .99999:
                raise ValueError(f"{tag} @ {frame}")


if __name__ == "__main__":
    import bpy
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path)
    cli.add_argument("--scene")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--save", type=Path)
    mode.add_argument("--verify", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    shots = load(args.csv, args.scene)
    if args.save:
        build(bpy, shots, args.save.resolve())
    else:
        verify(bpy, shots)
    print(bpy.app.version_string, "cuts", len(shots), "frames", shots[-1]["end"]+1)
