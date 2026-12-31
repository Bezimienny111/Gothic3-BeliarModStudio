"""Run in Blender with --background --python-exit-code 1 --python test_blender.py, or Python with bpy."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    import bpy
    import blender_beliar as addon

    # An embedded 2 x 2 PNG. No temporary image files are needed.
    raw = 'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAE0lEQVR4nGNkaGBgYGBgAhEMDAAGKgCE2O/yUgAAAABJRU5ErkJggg=='
    mat = 'g3_test.xshmat'
    packet = dict(format=addon.FORMAT, stamp='abc', center=[85000, -12000], radius=3000, images={mat:raw},
                  faces=[[0, [85000,300,-12000, 85100,300,-12000, 85100,300,-11900], [0,0,1,0,1,1], mat, 8],
                         [1, [85000,300,-12000, 85100,300,-11900, 85000,300,-11900], [0,0,1,1,0,1], mat, 8]])
    addon.register()
    obj = addon.import_terrain(packet, bpy.context)
    mesh = obj.data
    image = next(node.image for node in mesh.materials[0].node_tree.nodes if node.type == 'TEX_IMAGE')
    assert image.packed_file and list(image.size) == [2,2], list(image.size)
    assert .49 < image.pixels[1] < .51
    assert len(mesh.vertices) == 4 and mesh.polygons[0].normal.z > .99
    assert list(mesh.vertices[1].co) == [1, -1, 3]
    assert addon.export_terrain(obj)['faces'] == packet['faces']
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    mesh.vertices[0].co.z += 1
    mesh.uv_layers.active.data[0].uv.y -= .25
    out = addon.export_terrain(obj)
    assert out['stamp'] == 'abc' and out['faces'][0][2][1] == .25
    assert all(f[1][1] == 400 for f in out['faces'])
    addon.unregister()
    print('Blender', bpy.app.version_string, 'OK')


if __name__ == '__main__':
    main()
