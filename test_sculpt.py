"""Run python -B test_sculpt.py with Gothic 3 installed. No project or mod is written."""
from pathlib import Path

import numpy as np

from formats import archive, unpack, u32
from meshes import streams
from sculpt import export, heights, physics_arrays, validate
from studio import Studio
from terrain_checks import inspect


def collision_points(phys):
    offset = 64
    parts = []
    for _ in range(u32(phys, 60)):
        size = u32(phys, offset)
        parts.append(physics_arrays(phys[offset+8:offset+8+size])[0])
        offset += size+8
    return np.concatenate(parts)*100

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
shared = []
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
    shared.append(Path(name).name.lower())
    phys = files[name[:-6]+'.xnvmsh']
    distance = np.abs(collision_points(phys)-[x, y+40, z]).max(axis=1)
    assert distance.min() < .02
assert len(shared) >= 2
models = {Path(k).name.lower(): v for k,v in files.items() if k.endswith('.xcmsh')}
report, _ = inspect(s.catalog, models, s.sculpt)
assert all(row['status']=='countsOnly' for row in report['lighting']), report
assert not report['newOpenEdges']
models.pop(shared[0])
assert inspect(s.catalog,models,s.sculpt)[0]['newOpenEdges']

# Three distinct levels share X/Z at the seam of Myrtana cells 302 and 325.
x, y, z = -116484.78125, 4275.03271484375, 100480.5625
stack = export(s.catalog, [dict(stroke, x=x, y=y, z=z, radius=300)])
assert len(stack)==4
for name, data in stack.items():
    points = streams(data)[0].reshape(-1,3) if name.endswith('.xcmsh') else collision_points(data)
    column = points[np.abs(points[:, ::2]-[x,z]).max(axis=1)<.02]
    assert np.allclose(np.unique(column[:, 1]), [y+40, 5389.74, 6194.519], atol=.02, rtol=0)
print('OK · terrain brushes, native mesh pairs, seams, stacked surfaces and collisions')
