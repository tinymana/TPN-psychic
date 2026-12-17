"""Shared by the two exporters."""
import bpy
def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
def flatten():
    """The Blender colours are a noise mix of a dark and a light tone. The web model gets the middle one, and the page adds its own grain."""
    for m in bpy.data.materials:
        b = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        for k in ('Base Color', 'Normal'):
            i = b.inputs[k]
            if not i.is_linked: continue
            n = i.links[0].from_node
            if n.type == 'MIX_RGB': i.default_value = [min(1, (x + y) / 2) for x, y in zip(n.inputs[1].default_value, n.inputs[2].default_value)]
            if n.type != 'TEX_IMAGE': m.node_tree.links.remove(i.links[0])
