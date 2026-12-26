"""Exercise real material, texture, topology and collision round-trips in memory."""
import base64
from io import BytesIO
from types import SimpleNamespace
import hashlib

import numpy as np
from PIL import Image

from catalog import GAME
from formats import genome, u32
from landscape import parts
from meshes import streams
from sculpt import export, validate
from textures import database, decode_image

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
cell = 'g3_myrtana_landscape_cell_155.xcmsh'
raw = catalog.meshes.read(cell)
arrays = next(parts(raw))[2]
points = arrays[1][arrays[0][:3, 0]]
faces = [dict(p=np.array([points[j], points[(j+1)%3], points.mean(0)]).ravel().tolist(),
              uv=[0, 0, 1, 0, .5, 1], m=name, s=8) for j in range(3)]
patch = dict(mode='mesh', cell=cell, faces={'0': faces})
result = export(catalog, [action, patch])
model, collision = result.values()
assert u32(model, 99) == u32(collision, 60)
assert streams(model)[1].size == streams(raw)[1].size+6
assert name in genome(model)[1]
assert next(parts(model))[2][12].max() == 1
try:
    validate([dict(patch, cell='../other.xcmsh')])
except ValueError:
    pass
else:
    raise AssertionError('Invalid cell accepted')
print('OK: custom XIMG, XSHMAT, subdivision, UVs and cooked terrain collision')
