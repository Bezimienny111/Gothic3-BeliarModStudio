"""Run python -B test_sculpt.py with Gothic 3 installed. No project or mod is written."""
import numpy as np

from formats import archive, unpack, u32
from meshes import streams
from sculpt import heights, physics_arrays, validate
from studio import Studio

stroke = dict(x=0, y=0, z=0, mode='raise', radius=900, power=40, target=0)
vertices = np.array([[0, 0, 0], [600, 0, 0], [900, 0, 0], [0, -1200, 0]])
assert np.allclose(heights(vertices, [stroke]), [40, 20, 0, -1200])
assert heights(vertices, [stroke, dict(stroke, mode='restore', power=100)])[0] == 0
assert heights(vertices, [dict(stroke, mode='level', target=80, power=50)])[0] == 40
for bad in (dict(radius=0), dict(power=float('nan')), dict(mode='level', target=501)):
    try:
        validate([dict(stroke, **bad)])
    except ValueError:
        continue
    raise AssertionError(bad)

s = Studio()
# A shared vertex in Myrtana near the corner of four cells.
x, y, z = 80518.0390625, 1532.622802734375, -19557.625
s.sculpt = [dict(stroke, x=x, y=y, z=z, radius=1500)]
package = s.package()
assert set(package) == {'mod.json', 'Readme/readme_pl.md', '_compiledMesh.m0x'}
raw = package['_compiledMesh.m0x']
files = {e[0]: unpack(raw, e) for e in archive(raw)}
assert len(files) == 8
shared = 0
for name, data in files.items():
    if not name.endswith('.xcmsh'):
        continue
    points, faces = streams(data)
    original, indices = streams(s.catalog.meshes.read(name.split('/')[-1].lower()))
    assert np.array_equal(faces, indices)
    assert np.array_equal(points.reshape(-1, 3)[:, ::2], original.reshape(-1, 3)[:, ::2])
    xyz = points.reshape(-1, 3)
    seam = xyz[(xyz[:, 0] == x) & (xyz[:, 2] == z)]
    if not len(seam):
        continue
    assert np.allclose(seam[:, 1], y+40)
    shared += 1
    phys = files[name[:-6]+'.xnvmsh']
    offset = 64
    parts = []
    for _ in range(u32(phys, 60)):
        size = u32(phys, offset)
        parts.append(physics_arrays(phys[offset+8:offset+8+size])[0])
        offset += size+8
    distance = np.abs(np.concatenate(parts)*100-[x, y+40, z]).max(axis=1)
    assert distance.min() < .02
assert shared >= 2
print('OK · terrain brushes, native mesh pair export, shared vertices and collisions')
