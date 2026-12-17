"""Turns Miss Linda into a light, jointed web model: one mesh per joint and material. The Blender arms have no joints, so this gives them shoulders, elbows and wrists.
   python -I tools/export_linda.py Miss_Linda.blend work_dir"""
import bpy, sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blend_common import select, flatten
from mathutils import Matrix, Vector
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); random.seed(7)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), use_scripts=False); flatten(); S = bpy.context.scene; D = bpy.data.objects
num = lambda n: int(n.rsplit('.', 1)[1]) if '.' in n else 0
base = lambda n: n.split('.')[0].strip()
ctl = D['Linda | CONTROLS']
for k in ('Talk', 'Turn', 'Nod', 'Blink'): ctl[k] = 0.                     # a neutral face to start from
ctl.update_tag(); bpy.context.view_layer.update()
root, head, jaw, lidl, lidr = ctl, D['Linda | Head'], D['Linda | Jaw'], D['Linda | Eyelid'], D['Linda | Eyelid.001']
for o in list(D):                                                          # the pose is frozen here; the web page does the moving from now on
    if o.animation_data:
        m = o.matrix_world.copy(); o.animation_data_clear(); o.matrix_world = m
bpy.context.view_layer.update(); J = {}
def joint(n, parent, at, rot=None):
    e = D.new('J_' + n, None); S.collection.objects.link(e); e.parent = parent; e.matrix_world = Matrix.Translation(at) @ (rot.to_matrix().to_4x4() if rot else Matrix()); J[n] = e; bpy.context.view_layer.update(); return e
body = joint('Body', root, Vector((0, .05, .55)))
for s, k in (('L', -1), ('R', 1)):
    a = joint('Shoulder_' + s, body, Vector((k * .50, .0, 1.42))); b = joint('Elbow_' + s, a, Vector((k * .72, -.36, 1.10))); joint('Wrist_' + s, b, Vector((k * .56, -.76, 1.13)))
for s, n in (('L', 'Eye'), ('R', 'Eye.001')): joint('Pupil_' + s, head, D[n].matrix_world.translation, D[n].matrix_world.to_euler()); joint('Ball_' + s, head, D[n].matrix_world.translation, D[n].matrix_world.to_euler())
C = [o for o in bpy.data.collections['Miss Linda'].all_objects if not o.hide_render]; geo = [o for o in C if o.type in ('MESH', 'CURVE')]
kinds = {o.name: 'nap' if '| nap' in o.name else 'curl' if base(o.name) == 'Curl' else 'body' for o in geo}; par = {o.name: o.parent for o in geo}
for o in geo:
    if o.data.users > 1: o.data = o.data.copy()
select(geo); bpy.ops.object.convert(target='MESH'); geo = list(bpy.context.selected_objects)
def mid(o): v = [o.matrix_world @ x.co for x in o.data.vertices]; return sum(v, Vector()) / len(v)
M = {o.name: mid(o) for o in geo}
for s, k in (('L', -1), ('R', 1)):
    br = M['Trim.018' if s == 'L' else 'Trim.021']; joint('Brow_' + s, head, br); joint('Ear_' + s, head, M['Felt.059' if s == 'L' else 'Felt.069'] + Vector((0, 0, -.05)))
def home(o):
    b, n, p = base(o.name), num(o.name), par[o.name]
    if '| nap' in o.name: return home(p)
    side = 'L' if M[o.name].x < 0 else 'R'
    if p == jaw: return jaw
    if p in (lidl, lidr): return p
    if p == head:
        m = o.data.materials[0].name
        if m in ('Pupil', 'Chestnut', 'Catchlight'): return J['Pupil_' + side]
        if b == 'Eye': return J['Ball_' + side]
        if o.name in ('Trim.018', 'Trim.021'): return J['Brow_' + side]
        if b == 'Star' or o.name in ('Trim.019', 'Trim.022'): return J['Ear_' + side]
        return head
    if b == 'Palm' or (b == 'Felt' and 1 <= n <= 20): return J[('Wrist_' if b == 'Palm' or (n - 1) % 10 > 1 else ('Shoulder_', 'Elbow_')[(n - 1) % 10]) + side]
    if b == 'Trim' and n <= 13: return J['Elbow_' + side] if M[o.name].y < -.45 else body
    return body
to = {o.name: home(o) for o in geo}; groups = {}
KEEP = {'Curl': .55, 'Face': .5, 'Chin': .5, 'Kaftan': .6}                  # share of the loose fuzz the web model keeps
for o in geo:
    if kinds[o.name] != 'nap': continue
    k = KEEP.get(base(o.name).replace(' ', ''), .6); me = o.data; n = len(me.polygons) // 3
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); drop = [v for i, v in enumerate(bm.verts) if random.Random(i // 4).random() > k]; bmesh.ops.delete(bm, geom=drop, context='VERTS'); bm.to_mesh(me); bm.free()
for o in geo:
    p = to[o.name]; mw = o.matrix_world.copy(); o.data.transform(p.matrix_world.inverted() @ mw); o.parent = p; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
    if kinds[o.name] in ('nap', 'curl'): o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    groups.setdefault((p.name, o.data.materials[0].name, kinds[o.name]), []).append(o)
final, NM = [], {root.name: 'Root', head.name: 'Head', jaw.name: 'Jaw', lidl.name: 'Lid_L', lidr.name: 'Lid_R'}
for (p, m, kind), obs in groups.items():
    for o in obs:
        for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    select(obs)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = f"{kind}~{m.replace(' ', '_')}~{NM.get(p, p[2:])}"; final.append(o)
for o, n in NM.items(): D[o].name = 'J_' + n
hm = head.matrix_world.copy(); head.parent = body; head.matrix_parent_inverse = Matrix(); head.matrix_world = hm; bpy.context.view_layer.update()
select([root, head, jaw, lidl, lidr, *J.values(), *final])
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'linda_raw.glb'), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_texcoords=False, export_materials='EXPORT', export_image_format='NONE')
print('parts', len(final), 'faces', sum(len(o.data.polygons) for o in final), flush=True)
for o in sorted(final, key=lambda o: -len(o.data.polygons))[:60]: print('  ', o.name, len(o.data.polygons))
for n in ('Brow_L', 'Ear_L', 'Pupil_L', 'Elbow_L', 'Wrist_L'): print(n, [round(x, 3) for x in J[n].matrix_world.translation])
