"""Check web and downloadable surfaces: blender -b -P tests/test_mesh_contacts.py

Use --python-exit-code 1 before -P when running as a release check.
"""
import csv
from itertools import combinations
import json
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "EUS-BodyParts3D-reference"


def web_surfaces():
    script = (ROOT / "reference.js").read_text()
    parts, _ = json.JSONDecoder().raw_decode(script.split("const parts=", 1)[1])
    return {
        part["id"]: BVHTree.FromPolygons(part["v"], part["f"], all_triangles=True)
        for part in parts
    }


def asset_surfaces(path):
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
    surfaces = {}
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        identifier = obj["atlas_id"]
        assert identifier not in surfaces, identifier
        vertices = []
        for vertex in obj.data.vertices:
            x, y, z = obj.matrix_world @ vertex.co
            vertices.append((1000*x, 1000*z, -1000*y))
        faces = [p.vertices[:] for p in obj.data.polygons]
        surfaces[identifier] = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    return surfaces


def verify(label, surfaces, identifiers, known, joins):
    assert set(surfaces) == identifiers, f"{label}: unexpected mesh inventory"
    contacts = {pair for pair in combinations(sorted(surfaces), 2)
                if surfaces[pair[0]].overlap(surfaces[pair[1]])}
    assert not contacts - known, f"{label}: new surface intersections {contacts - known}"
    assert not joins - contacts, f"{label}: missing junction contacts {joins - contacts}"

    # Fixed landmarks on the source FJ3079 surface. Test both ends in every
    # representation so a translated or swapped derivative cannot pass by touching elsewhere.
    for point, ids, radius_mm in [
        ((-22.93, 1161.11, 30.38), ("FJ3079", "FJ3080", "FJ3079-distal"), 0.7),
        ((-43.27, 1100.76, 20.08), ("FJ3079-distal", "FJ1896", "FJ2573"), 1.5),
    ]:
        for identifier in ids:
            assert surfaces[identifier].find_nearest(point)[3] < radius_mm, (label, identifier, point)

    # Atlas coordinates in mm, +Z anterior. Surface nonintersection alone
    # cannot detect accidentally placing a vessel on the wrong side of D3.
    for x, y, anterior, posterior in [
        (-6, 1080, "FJ1928", "FJ2573"), (-6, 1080, "FJ2011", "FJ2573"),
        (-13, 1075, "FJ3647", "FJ2573"), (-13, 1078, "FJ3647", "FJ2573"),
        (-12, 1081, "FJ3647", "FJ2573"), (-6, 1080, "FJ2573", "FJ3659"),
        (5, 1090, "FJ2573", "FJ1932"), (8, 1094, "FJ2573", "FJ1932"),
    ]:
        front = surfaces[posterior].ray_cast((x, y, 200), (0, 0, -1))[0]
        back = surfaces[anterior].ray_cast((x, y, -200), (0, 0, 1))[0]
        assert front and back and back.z > front.z, (label, x, y, anterior, posterior)
    print(f"{label}: {len(surfaces)} meshes, {len(contacts)} contacting pairs, D3 order verified")
    return contacts


def main():
    with Path(__file__).with_name("mesh_contacts.tsv").open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    def pair(row):
        return tuple(sorted((row["mesh_a"], row["mesh_b"])))
    known = {pair(row) for row in rows}
    joins = {pair(row) for row in rows if row["status"] == "连接区域"}
    web = web_surfaces()
    assert len(web) == 34, "Update the asset inventory if structures have been added"
    contacts = verify("web", web, set(web), known, joins)
    for suffix in (".blend", ".glb"):
        exported = asset_surfaces(ASSETS.with_suffix(suffix))
        assert verify(suffix, exported, set(web), known, joins) == contacts


if __name__ == "__main__":
    main()
