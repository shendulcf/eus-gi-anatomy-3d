"""Rebuild the companion GLB and update the offline atlas beside this .blend.
Run: blender -b BTCV-0001.blend -P export_assets.py
The CT and segmentation volumes stay in their original case-local coordinate system.
"""
import bpy
import json
from pathlib import Path
from mathutils import Matrix, Vector

out=Path(bpy.data.filepath).resolve().parent
root=bpy.data.objects['EUS_AnatomyRoot']
objects=sorted((o for o in bpy.data.objects if o.get('role')=='interactive'),key=lambda o:o['display_id'])
scene=bpy.context.scene
assets=[]
for o in objects:
    local=root.matrix_world.inverted() @ o.matrix_world
    o.data.calc_loop_triangles()
    base=o.active_material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value
    def srgb(x):
        s=12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
        return min(255,max(0,round(255*s)))
    color='#'+''.join(f'{srgb(x):02x}' for x in base[:3])
    assets.append(dict(k=o['display_id'],asset_id=o['asset_id'],name=o['label_zh'],source=o['source'],c=color,
        v=[[round(x,3) for x in local @ v.co] for v in o.data.vertices],f=[list(t.vertices) for t in o.data.loop_triangles]))
atlas=out/'atlas.html'
page=atlas.read_text()
start,end='/*ASSETS_BEGIN*/','/*ASSETS_END*/'
before,old=page.split(start);_,after=old.split(end)
replacement=before+start+json.dumps(assets,separators=(',',':'),ensure_ascii=False)+end+after
manifest_path=out/'geometry.json'
manifest=json.loads(manifest_path.read_text())
stations=manifest['stations']
rig=bpy.data.objects['EUS_ProbeRig']
saved_frame=scene.frame_current
routes=[]
try:
    for i,st in enumerate(stations):
        scene.frame_set(13+25*i)
        local=root.matrix_world.inverted() @ rig.matrix_world
        from math import radians,cos,sin
        u,v=Vector(st['u']),Vector(st['v'])
        angle=radians(st['base'])
        expected=v*cos(angle)+u.cross(v)*sin(angle)
        if ((local.translation-Vector(st['p'])).length>.01
            or (local.to_3x3() @ Vector((0,1,0))-expected).length>.001
            or (local.to_3x3() @ Vector((1,0,0))-u).length>.001):
            raise ValueError(f"Station {st['name']} differs from its registered CT sampling frame.")
        paths=[o for o in bpy.data.collections['Scope_Routes'].objects if o.get('station')==st['name']]
        if len(paths)!=1:raise ValueError(f"Expected one route for {st['name']}.")
        route=paths[0]
        if len(route.data.splines)!=1 or route.data.splines[0].type!='POLY':
            raise ValueError('Routes must contain one polyline in local millimetres.')
        transform=root.matrix_world.inverted() @ route.matrix_world
        points=[[round(v,3) for v in transform @ point.co.xyz] for point in route.data.splines[0].points]
        if not points or (Vector(points[-1])-Vector(st['p'])).length>.1:
            raise ValueError(f"Route endpoint differs from probe origin at {st['name']}.")
        routes.append(points)
finally:
    scene.frame_set(saved_frame)
root['scan_stations_json']=json.dumps([
    {**{key:st[key] for key in ('name','p','u','v','base')},'route_local_mm':points}
    for st,points in zip(stations,routes)],ensure_ascii=False,separators=(',',':'))
start,end='/*ROUTES_BEGIN*/','/*ROUTES_END*/'
before,old=replacement.split(start);_,after=old.split(end)
replacement=before+start+json.dumps(routes,separators=(',',':'))+end+after
manifest['scope_routes']['stations']=routes
manifest['interactive_triangles']=sum(len(a['f']) for a in assets)
# glTF uses metres and Y up. Apply the unit conversion only to the exported root.
world=root.matrix_world.copy()
was_hidden=[o.hide_render for o in objects]
try:
    bpy.ops.object.select_all(action='DESELECT')
    root.matrix_world=Matrix.Scale(.001,4)
    for obj in [root,*objects]:obj.select_set(True)
    for obj in objects:obj.hide_render=False
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(out/'BTCV-0001.stage.glb'),export_format='GLB',use_selection=True,
        export_yup=True,export_extras=True,export_animations=False,export_cameras=False,export_lights=False)
finally:
    root.matrix_world=world
    for obj,value in zip(objects,was_hidden):obj.hide_render=value
    bpy.context.view_layer.update()
(out/'BTCV-0001.stage.glb').replace(out/'BTCV-0001.glb')
atlas.with_suffix('.stage').write_text(replacement)
atlas.with_suffix('.stage').replace(atlas)

manifest_path.with_suffix('.stage').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
manifest_path.with_suffix('.stage').replace(manifest_path)
