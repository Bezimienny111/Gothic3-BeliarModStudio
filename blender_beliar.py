"""Blender add-on for the terrain exchange format used by Gothic3 Beliar Mod Studio."""
bl_info = {
    "name": "Gothic3 Beliar Mod Studio · Terrain",
    "author": "Gothic3 Beliar Mod Studio",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "File > Import / Export",
    "category": "Import-Export",
}

import base64
import json
from pathlib import Path

import bpy
from bpy_extras.io_utils import ImportHelper, ExportHelper

FORMAT = 'BeliarTerrain/1'
# Gothic's terrain faces use the opposite winding. Keep per-loop UVs in sync.
ORDER = (0, 2, 1)


def material(name, surface, png):
    mat = bpy.data.materials.new(name)
    mat['beliar_material'] = name
    mat['beliar_surface'] = surface
    if png:
        raw = base64.b64decode(png, validate=True)
        image = bpy.data.images.new(name+'.png', width=1, height=1)
        image.pack(data=raw, data_len=len(raw))
        image.source = 'FILE'
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True
        tree = mat.node_tree
        shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        tex.location = (shader.location.x-320, shader.location.y)
        tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    return mat


def import_terrain(packet, context):
    if packet.get('format') != FORMAT or not packet.get('faces'):
        raise ValueError('Expected a Studio .beliar terrain file.')
    ox, oz = packet['center']
    radius = packet['radius']
    vertices, triangles, border, slots = {}, [], [], {}
    faces = packet['faces']
    for i, (face_id, coords, uv, name, surface) in enumerate(faces):
        if face_id != i or len(coords) != 9 or len(uv) != 6:
            raise ValueError('Invalid source triangle.')
        indices = []
        for k in ORDER:
            x, y, z = coords[3*k:3*k+3]
            v = ((x-ox)/100, (oz-z)/100, y/100)
            if v not in vertices:
                if max(abs(x-ox), abs(z-oz)) >= radius:
                    border.append(len(vertices))
                vertices[v] = len(vertices)
            indices.append(vertices[v])
        triangles.append(indices)
        slots.setdefault((name, surface), len(slots))

    mesh = bpy.data.meshes.new(f'G3_{ox}_{oz}')
    mesh.from_pydata(list(vertices), [], triangles)
    for name, surface in slots:
        mesh.materials.append(material(name, surface, packet.get('images', {}).get(name)))
    mesh.uv_layers.new(name='Beliar_UV')
    mesh.attributes.new('beliar_face', 'INT', 'FACE')
    mesh.attributes.new('beliar_corner', 'INT', 'CORNER')
    ids = mesh.attributes['beliar_face'].data
    corners = mesh.attributes['beliar_corner'].data
    uvs = mesh.uv_layers.active.data
    for poly, (idx, _, uv, name, surface) in zip(mesh.polygons, faces):
        ids[poly.index].value = idx+1
        poly.material_index = slots[name, surface]
        for loop, k in zip(poly.loop_indices, ORDER):
            uvs[loop].uv = (uv[k*2], 1-uv[k*2+1])
            corners[loop].value = k+1
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj['beliar_info'] = json.dumps({k: packet[k] for k in ('format', 'stamp', 'center', 'radius')})
    obj['beliar_count'] = len(faces)
    context.collection.objects.link(obj)
    group = obj.vertex_groups.new(name='Beliar_Border')
    if border:
        group.add(border, 1., 'REPLACE')
    for item in context.selected_objects:
        item.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj
    return obj


def export_terrain(obj):
    if not obj or obj.type != 'MESH' or 'beliar_info' not in obj:
        raise ValueError('Select the terrain imported from Studio.')
    if obj.mode != 'OBJECT' or obj.modifiers:
        raise ValueError('Use Object Mode and apply or remove modifiers first. Preserve topology.')
    packet = json.loads(obj['beliar_info'])
    ox, oz = packet['center']
    mesh = obj.data
    if len(mesh.polygons) != obj['beliar_count'] or not mesh.uv_layers.active:
        raise ValueError('Keep the original triangles and UV map.')
    ids = mesh.attributes['beliar_face'].data
    corners = mesh.attributes['beliar_corner'].data
    uvs = mesh.uv_layers.active.data
    matrix = obj.matrix_world
    faces = packet['faces'] = [None]*len(mesh.polygons)
    for poly in mesh.polygons:
        idx = ids[poly.index].value-1
        order = [corners[i].value-1 for i in poly.loop_indices]
        if sorted(order) != [0, 1, 2] or not 0 <= idx < len(faces) or faces[idx] is not None:
            raise ValueError('Lost original face or corner IDs. Preserve topology.')
        mat = mesh.materials[poly.material_index]
        if not mat or 'beliar_material' not in mat:
            raise ValueError('Assign an imported Beliar material.')
        p, uv = [0]*9, [0]*6
        for loop, k in zip(poly.loop_indices, order):
            x, y, z = matrix @ mesh.vertices[mesh.loops[loop].vertex_index].co
            p[3*k:3*k+3] = [ox+x*100, z*100, oz-y*100]
            u, v = uvs[loop].uv
            uv[2*k:2*k+2] = [u, 1-v]
        faces[idx] = [idx, p, uv, mat['beliar_material'], mat['beliar_surface']]
    return packet


class ImportBeliar(bpy.types.Operator, ImportHelper):
    bl_idname = 'import_scene.beliar_terrain'
    bl_label = 'Import Beliar Terrain'
    bl_options = {'UNDO'}
    filename_ext = '.beliar'
    filter_glob: bpy.props.StringProperty(default='*.beliar', options={'HIDDEN'})

    def execute(self, context):
        try:
            path = Path(self.filepath)
            if path.stat().st_size > 128*1024**2:
                raise ValueError('File exceeds 128 MB.')
            import_terrain(json.loads(path.read_text(encoding='utf-8')), context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class ExportBeliar(bpy.types.Operator, ExportHelper):
    bl_idname = 'export_scene.beliar_terrain'
    bl_label = 'Export Beliar Terrain'
    filename_ext = '.beliar'
    filter_glob: bpy.props.StringProperty(default='*.beliar', options={'HIDDEN'})

    def execute(self, context):
        try:
            output = json.dumps(export_terrain(context.active_object), allow_nan=False, separators=(',', ':'))
            Path(self.filepath).write_text(output, encoding='utf-8')
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def menu_import(self, context):
    self.layout.operator(ImportBeliar.bl_idname, text="Gothic3 Beliar Terrain (.beliar)")


def menu_export(self, context):
    self.layout.operator(ExportBeliar.bl_idname, text="Gothic3 Beliar Terrain (.beliar)")


def register():
    bpy.utils.register_class(ImportBeliar)
    bpy.utils.register_class(ExportBeliar)
    bpy.types.TOPBAR_MT_file_import.append(menu_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.types.TOPBAR_MT_file_import.remove(menu_import)
    bpy.utils.unregister_class(ExportBeliar)
    bpy.utils.unregister_class(ImportBeliar)


if __name__ == '__main__':
    register()
