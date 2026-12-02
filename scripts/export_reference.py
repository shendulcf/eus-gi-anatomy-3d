"""Export the BodyParts3D reference viewer meshes using Blender in background mode.

blender -b --factory-startup --python-exit-code 1 -P scripts/export_reference.py -- output-dir
"""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/ashemag/human-atlas/blob/1c38bf35c254a891200d3cedecfd57abebe83d8d/public/ATTRIBUTION.md"
CREDIT = "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"


def linear_color(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def build_mesh(part, collection, parent):
    name = f'{part["en"]} ({part["id"]})'
    vertices = [(x * 0.001, -z * 0.001, y * 0.001) for x, y, z in part["v"]]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], part["f"])
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    obj["label_zh"] = part["zh"]
    if part["concept"].startswith("FMA"):
        obj["fma_id"] = part["concept"]
    else:
        obj["anatomical_concept"] = part["concept"]
    obj["atlas_id"] = part["id"]
    obj["bodyparts3d_id"] = part.get("sourceId", part["id"])

    material = bpy.data.materials.new(name)
    hex_color = part["color"].removeprefix("#")
    color = tuple(linear_color(int(hex_color[i:i + 2], 16) / 255) for i in (0, 2, 4))
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.65
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return vertices


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    script = (ROOT / "reference.js").read_text(encoding="utf-8")
    parts, _ = json.JSONDecoder().raw_decode(script.split("const parts=", 1)[1].lstrip())

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    parent = bpy.data.objects.new("BodyParts3D upper abdomen reference", None)
    scene.collection.objects.link(parent)
    parent["attribution"] = CREDIT
    parent["license_url"] = LICENSE
    parent["upstream"] = SOURCE
    collections = {}
    vertices = []
    for part in parts:
        group = part["group"]
        if group not in collections:
            collections[group] = bpy.data.collections.new(group)
            scene.collection.children.link(collections[group])
        vertices.extend(build_mesh(part, collections[group], parent))

    centre = Vector([(min(axis) + max(axis)) / 2 for axis in zip(*vertices)])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_location = centre
                area.spaces.active.region_3d.view_distance = 0.45
                area.spaces.active.shading.color_type = "MATERIAL"
    bpy.data.texts.new("Attribution").write((ROOT / "ATTRIBUTION.md").read_text(encoding="utf-8"))
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "EUS-BodyParts3D-reference.blend"))
    bpy.ops.export_scene.gltf(
        filepath=str(output / "EUS-BodyParts3D-reference.glb"),
        export_format="GLB",
        export_extras=True,
    )


if __name__ == "__main__":
    main()
