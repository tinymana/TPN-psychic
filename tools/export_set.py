"""Turns the parlour into a web set with its Cycles light baked in: the room light, the candlelight and the crystal ball's glow each on their own, so the page can flicker and swell them live.
   pip install bpy    then:   python -I tools/export_set.py Deh_Card_Dont_Lie.blend work_dir [texture size] [samples]"""
import bpy, sys, os, time, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blend_common import select, flatten
src, out = sys.argv[1], sys.argv[2]; SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 3072; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 48
os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), use_scripts=False); S = bpy.context.scene; D = bpy.data
linda = set(D.collections['Miss Linda'].all_objects); spread = {o for c in ('THE MOON', 'THE SUN', 'THE STAR') for o in [D.objects[c], *D.objects[c].children_recursive]}
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.use_denoising = True
for o in spread: o.hide_render = True                                                       # the page deals its own cards
def inputs(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
def hide(os_, h):
    for o in os_: o.hide_render = h
c = D.cameras.new('ENV'); pano = D.objects.new('ENV', c); S.collection.objects.link(pano); pano.location = (0, -2.4, 2.1); pano.rotation_euler = (math.pi / 2, 0, 0); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'
hide(linda, True); S.camera = pano; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 512, 256, 100; S.cycles.samples = 96; S.render.image_settings.file_format = 'HDR'; S.render.filepath = os.path.join(out, 'env.hdr'); bpy.ops.render.render(write_still=True)
for o in linda: o.hide_render = '| nap' in o.name                                           # she stays for the bake, so her soft shadow is on the table and the velvet
def merge(obs, name):
    for o in obs:
        if o.data.users > 1: o.data = o.data.copy()
    select(obs); bpy.ops.object.convert(target='MESH'); obs = list(bpy.context.selected_objects)
    select(obs); bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); select(obs); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); select(obs)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o
parts = {}; fl = sorted((o for o in S.objects if o.type == 'MESH' and o.data.materials[0].name == 'Amber' and o not in spread), key=lambda o: o.matrix_world.translation.x)
for o in S.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT') or o in linda or o.hide_render: continue
    n, m = o.name.split('.')[0], o.data.materials[0].name if o.data.materials else ''
    if o in fl: k = f'FLAME_{fl.index(o)}'
    elif n == 'Crystal ball': k = 'BALL'
    elif m == 'Marquee': k = 'BULBS' if n == 'Felt' else 'MOON' if n == 'Crescent' or (n == 'Star' and len(o.data.vertices) == 17) else 'SIGN' if o.type == 'FONT' else 'STARS'
    elif n == 'Felt' and m == 'Emerald': k = 'ORB'
    else: k = 'ROOM' if max(o.dimensions) > 4 else 'SET'
    parts.setdefault(k, []).append(o)
print({k: len(v) for k, v in parts.items()}, [(o.name, [round(x, 2) for x in o.dimensions]) for o in parts['ROOM']], flush=True); P = {k: merge(v, k) for k, v in parts.items()}
for o in P.values():
    for l in list(o.data.uv_layers): o.data.uv_layers.remove(l)
S.cycles.samples = SPP; S.cycles.use_adaptive_sampling = False; S.cycles.max_bounces = 5; S.cycles.diffuse_bounces = 3; S.cycles.sample_clamp_indirect = 3; S.render.bake.margin = 8; S.render.bake.use_pass_direct = S.render.bake.use_pass_indirect = S.render.bake.use_pass_color = True
lights = [o for o in D.objects if o.type == 'LIGHT']; fire = [o for o in lights if o.name.startswith('Practical') and o.data.color[0] == 1 and o.data.color[2] < .2 and o.data.energy < 10]; glow = [o for o in lights if o.name == 'Practical.006']; rest = [o for o in lights if o not in fire + glow]
print('candles', len(fire), 'ball', len(glow), 'room', len(rest), flush=True); glow[0].data.energy = 14
world = [n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND'][0].inputs['Strength']; E = {k: inputs(D.materials[k])['Emission Strength'] for k in ('Amber', 'Marquee', 'Scrying glass')}; was = {k: v.default_value for k, v in E.items()}; hide([P['BALL']], False)
PASS = {'main': (rest, 1., ('Marquee',), 1), 'fire': (fire, 0., ('Amber',), 2), 'ball': (glow, 0., (), 3)}
for k in ('SET', 'ROOM'):
    o = P[k]; uv = o.data.uv_layers.new(name='LM'); o.data.uv_layers.active = uv; uv.active_render = True
    select([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0008, area_weight=0., scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    for p, (on, w, em, div) in PASS.items():
        hide(lights, True); hide(on, False); world.default_value = w
        for x, i in E.items(): i.default_value = was[x] if x in em else 0.
        hide([P['BALL']], p == 'ball')                                                       # the lamp is inside it
        n = (SIZE if k == 'SET' else SIZE * 2 // 3) // div; img = D.images.new(f'BAKE{k}{p}', n, n, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'; mine = []
        for m in o.data.materials:
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; mine.append((m, t))
            for x in m.node_tree.nodes: x.select = False
            t.select = True; m.node_tree.nodes.active = t
        select([o]); t = time.time(); bpy.ops.object.bake(type='DIFFUSE'); a = np.empty(n * n * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(n, n, 4)[::-1, :, :3]; np.save(os.path.join(out, f'{k.lower()}_{p}.npy'), a.astype(np.float16)); print(k, p, len(o.data.polygons), 'faces, bake', round(time.time() - t), 's, brightest', round(float(np.percentile(a, 99.9)), 2), flush=True)
        for m, t in mine: m.node_tree.nodes.remove(t)
for x, i in E.items(): i.default_value = was[x]
flatten(); select(list(P.values()))
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'set_raw.glb'), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_normals=True, export_texcoords=True, export_materials='EXPORT', export_image_format='NONE'); print('done', flush=True)
