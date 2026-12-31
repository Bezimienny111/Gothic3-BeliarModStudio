"""Exercise real material, texture, topology and collision round-trips in memory."""
import base64
from io import BytesIO
from types import SimpleNamespace
import hashlib
import struct

import numpy as np
from PIL import Image

from catalog import GAME
from formats import genome, u32
from landscape import parts
from lighting import trial_lightmap
from meshes import streams
from sculpt import export, validate
from textures import database, decode_image
from terrain_checks import (correspondence, edited_lightmaps, inspect, lightmap_groups,
                            remap_lightmap, samples_by_vertex, vertex_keys)

catalog = SimpleNamespace(game=GAME, selected=[], alternative=False)
db = database(catalog)
sample = BytesIO()
Image.new('RGB', (128, 128), (30, 130, 55)).save(sample, 'PNG')
png = sample.getvalue()
name = 'g3s_'+hashlib.sha256(png).hexdigest()[:20]+'.xshmat'
action = dict(mode='image', name=name, png=base64.b64encode(png).decode())
mat, img = db.custom(action)
assert any(name[:-7] in key for key in genome(mat)[1])
assert abs(decode_image(img).getpixel((0, 0))[1]-130) < 6
for level in range(1,8):
    mip = decode_image(img,level)
    assert mip.size==(128>>level,)*2 and abs(mip.getpixel((0,0))[1]-130)<6
for raw_image,level in ((img,-1),(img,8),(img[:u32(img,10)-1],7)):
    try:
        decode_image(raw_image,level)
    except ValueError:
        continue
    raise AssertionError('Invalid XIMG mip accepted')

# Two blocks at 8 x 4, then one each at 4 x 2, 2 x 1 and 1 x 1.
header = bytearray(img[:87])
header[71:75] = b'DXT3'
struct.pack_into('<II', header, 47, 8, 4)
struct.pack_into('<I', header, 63, 4)
blocks = b''.join(bytes([17 * n]) * 8 + bytes(8) for n in range(1, 6))
struct.pack_into('<I', header, 10, len(header) + len(blocks))
mips = [decode_image(bytes(header) + blocks, i) for i in range(4)]
assert [im.size for im in mips] == [(8, 4), (4, 2), (2, 1), (1, 1)]
assert [im.getpixel((0, 0))[3] for im in mips] == [17, 51, 68, 85]
assert mips[0].getpixel((7, 3))[3] == 34

cell = 'g3_myrtana_landscape_cell_155.xcmsh'
raw = catalog.meshes.read(cell)
arrays = next(parts(raw))[2]
points = arrays[1][arrays[0][:3, 0]]
faces = [dict(p=np.array([points[j], points[(j+1)%3], points.mean(0)]).ravel().tolist(),
              uv=[0, 0, 1, 0, .5, 1], m=name, s=8) for j in range(3)]
patch = dict(mode='mesh', cell=cell, faces={'0': faces})
try:
    export(catalog,[action,patch],{catalog.meshes.resource_path(cell):'stale'})
except ValueError as exc:
    assert 'Zmieniona siatka' in str(exc)
else:
    raise AssertionError('Changed terrain source accepted')
result = export(catalog, [action, patch])
model, collision = result.values()
assert u32(model, 99) == u32(collision, 60)
assert streams(model)[1].size == streams(raw)[1].size+6
assert name in genome(model)[1]
assert next(parts(model))[2][12].max() == 1
report, warnings = inspect(catalog, {cell:model}, [patch])
assert report['lighting'][0]['status']=='mismatch' and not report['newOpenEdges'], report
mapping = report['lighting'][0]['mapping']
assert mapping['missing']>0 and mapping['otherIndex']>0
assert sum(mapping.values())==sum(report['lighting'][0]['vertices'])
keys = np.array([1,1,2],dtype='<i4')
sample = [(np.array([3,4,5]),np.zeros(3))]
assert correspondence([keys],[np.array([1,2,1,7],dtype='<i4')],sample)==dict(
    sameIndex=1,otherIndex=1,ambiguous=1,missing=1)
assert any('XLMP' in w for w in warnings)
assert not edited_lightmaps(catalog, [patch], result)

# Moving a triangle into a new material changes its group and vertex indices.
paint = dict(patch, faces={'0':[dict(faces[0], p=points.ravel().tolist())]})
painted = export(catalog, [action, paint])
visual = painted[catalog.meshes.resource_path(cell)]
path, original = next(iter(edited_lightmaps(catalog, [paint]).items()))
updated = edited_lightmaps(catalog, [paint], painted)[path]
assert updated!=original
assert remap_lightmap(updated, cell, visual, raw)==original
before = lightmap_groups(original, cell)
rgb = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in before])
directions = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in before])
assert trial_lightmap(original,cell,raw,rgb,directions,True)==original
size = sum(len(a[1]) for _,_,a in parts(model))
colors = np.tile([123,64,5],(size,1))
trial = trial_lightmap(original,cell,model,colors,np.zeros((size,3)),True)
for (_,_,a),(c,v) in zip(parts(model),lightmap_groups(trial,cell),strict=True):
    assert np.array_equal(a[5].ravel()>>24,c.view('<u4')>>24)
    assert (c.view('u1').reshape(-1,4)[:,:3]==[5,64,123]).all()
    assert (v.view('<f4').reshape(-1,3)==[1,0,0]).all()
after = lightmap_groups(updated, cell)
assert len(after)==len(before)+1
samples = samples_by_vertex([vertex_keys(a) for _,_,a in parts(raw)], before)
for (_,_,a),(colors,directions) in zip(parts(visual),after,strict=True):
    for k,c,v in zip(vertex_keys(a),colors,directions,strict=True):
        assert samples[k.tobytes()]==c.tobytes()+v.tobytes()
report, warnings = inspect(catalog, {cell:visual}, [paint], {path.lower():updated})
assert report['lighting'][0]['status']=='remapped' and not any('XLMP' in w for w in warnings)
bad = bytearray(original)
bad[90] ^= 1  # High byte of the first packed colour disagrees with XCMSH.
assert remap_lightmap(bytes(bad), cell, raw, visual) is None

# These terrain cells have coincident vertices with distinct alpha in stream 5.
for number in (202,230,240):
    desert = f'g3_varant_landscape_cell_{number}.xcmsh'
    desert_model = catalog.meshes.read(desert)
    brush = dict(paint,cell=desert)
    _,desert_map = next(iter(edited_lightmaps(catalog,[brush]).items()))
    assert remap_lightmap(desert_map,desert,desert_model,desert_model)==desert_map
    corners = next(parts(desert_model))[2]
    face = dict(paint['faces']['0'][0],p=corners[1][corners[0][:3,0]].ravel().tolist())
    brush['faces'] = {'0':[face]}
    files = export(catalog,[action,brush])
    rebuilt = files[catalog.meshes.resource_path(desert)]
    _,mapped = next(iter(edited_lightmaps(catalog,[brush],files).items()))
    assert remap_lightmap(mapped,desert,rebuilt,desert_model)==desert_map
try:
    lightmap_groups(raw, cell)
except ValueError:
    pass
else:
    raise AssertionError('Mesh accepted as a lightmap')
try:
    validate([dict(patch, cell='../other.xcmsh')])
except ValueError:
    pass
else:
    raise AssertionError('Invalid cell accepted')
print('OK: custom XIMG, XSHMAT, subdivision, UVs and cooked terrain collision')
