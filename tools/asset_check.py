"""Read-only inventory of a Blender character file. No material or file paths exported."""
import argparse
import hashlib
import json
import struct
import sys


def signature(mesh):
    h = hashlib.sha256()
    for face in mesh.polygons:
        h.update(struct.pack("<I", len(face.vertices)))
        for i in face.vertices:
            h.update(struct.pack("<I", i))
    topology = h.hexdigest()
    for v in mesh.vertices:
        h.update(struct.pack("<3f", *v.co))
    return dict(vertices=len(mesh.vertices), faces=len(mesh.polygons), topology=topology,
                local_geometry=h.hexdigest(), shape_keys=len(mesh.shape_keys.key_blocks) if mesh.shape_keys else 0)


def report(bpy, body):
    result = {"blender": bpy.app.version_string, "scenes": [], "meshes": {}}
    for scene in bpy.data.scenes:
        meshes = [o for o in scene.objects if o.type == "MESH"]
        result["scenes"].append(dict(scene=scene.name, meshes=len(meshes),
                                     rigs=sum(o.type == "ARMATURE" for o in scene.objects),
                                     body_present=any(o.data.name == body for o in meshes)))
        for obj in meshes:
            if obj.data.name not in result["meshes"]:
                result["meshes"][obj.data.name] = signature(obj.data)
    return result


if __name__ == "__main__":
    import bpy
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--body", default="Body", help="共享身体的网格数据名")
    cli.add_argument("--require", nargs="+", default=[], help="需要引用该网格的场景名")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    data = report(bpy, args.body)
    print(json.dumps(data, ensure_ascii=False, sort_keys=True))
    missing = set(args.require) - {s["scene"] for s in data["scenes"] if s["body_present"]}
    if missing:
        raise ValueError(f"缺少场景或共享身体 {sorted(missing)}")
