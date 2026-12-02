"""Run with blender -b --python-exit-code 1 -P tests/test_smv_crossing.py."""
import json
from pathlib import Path

from mathutils.bvhtree import BVHTree


def check_crossing():
    script = (Path(__file__).resolve().parents[1] / "reference.js").read_text()
    parts, _ = json.JSONDecoder().raw_decode(script.split("const parts=", 1)[1])
    meshes = {part["id"]: part for part in parts}

    def surface(identifier):
        mesh = meshes[identifier]
        return BVHTree.FromPolygons(mesh["v"], mesh["f"], all_triangles=True)

    vein = surface("FJ3647")
    duodenum = surface("FJ2573")
    assert not vein.overlap(duodenum), "SMV intersects the duodenal surface"

    # Along these anterior/posterior rays at D3, the whole vein precedes the bowel.
    for x, y in [(-13, 1075), (-13, 1078), (-12, 1081)]:
        front_bowel = duodenum.ray_cast((x, y, 200), (0, 0, -1))[0]
        back_vein = vein.ray_cast((x, y, -200), (0, 0, 1))[0]
        assert front_bowel is not None and back_vein is not None, (x, y)
        assert back_vein.z > front_bowel.z, (x, y, back_vein.z, front_bowel.z)
    print("SMV and duodenum are disjoint; anterior crossing verified.")


if __name__ == "__main__":
    check_crossing()
