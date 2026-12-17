"""Renames Miss Marigold to Miss Linda inside a Blender file, without touching a single vertex, colour or control.
Blender's drivers point at objects, not at their names, so they follow the rename. This checks that they still move her, then saves a copy.
   pip install bpy==4.3.0      python tools/rename_linda.py in.blend out.blend"""
import bpy, sys
src, dst = sys.argv[-2:]; bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
new = lambda s: s.replace('Miss Marigold', 'Miss Linda').replace('Marigold', 'Linda').replace('marigold', 'linda')
def drivers():
    return [(o, d) for o in bpy.data.objects if o.animation_data for d in o.animation_data.drivers]
def measure():
    """Where everything on the rig ends up when each control is pushed."""
    c = next((o for o in bpy.data.objects if o.name.endswith('| CONTROLS')), None)
    if not c: return {}
    r = {}
    for k in ('Talk', 'Turn', 'Nod', 'Blink'):
        was = c[k]; c[k] = .5; c.update_tag(); bpy.context.view_layer.update(); r[k] = [tuple(round(x, 5) for row in o.matrix_world for x in row) for o, _ in drivers()]; c[k] = was
    c.update_tag(); bpy.context.view_layer.update(); return r
before = measure(); n = 0
for group in ('objects', 'collections', 'cameras', 'materials', 'meshes', 'scenes', 'worlds', 'curves', 'lights'):
    for x in getattr(bpy.data, group):
        if new(x.name) != x.name: print(f'{group}: {x.name} > {new(x.name)}'); x.name = new(x.name); n += 1
        for k in list(x.keys()):
            if isinstance(x[k], str) and new(x[k]) != x[k]: x[k] = new(x[k]); n += 1
for o, d in drivers():
    for v in d.driver.variables:
        for t in v.targets:
            assert t.id is not None, f'{o.name} lost its control'; t.data_path = new(t.data_path)
    assert d.is_valid, f'{o.name}: a driver broke'
assert measure() == before, 'the controls move her differently than before'
left = [x.name for g in ('objects', 'collections', 'cameras', 'materials') for x in getattr(bpy.data, g) if 'arigold' in x.name]; assert not left, left
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print(n, 'names changed,', len(drivers()), 'drivers checked, saved', dst)
