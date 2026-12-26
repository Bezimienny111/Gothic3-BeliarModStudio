"""Workshop relief and ground picking in G3 world centimetres."""
from functools import lru_cache
import mmap
from io import BytesIO

import numpy as np
from PIL import Image

from formats import archive, check, unpack, u32
from sculpt import physics_arrays

WEST, NORTH, WIDTH = -250000, 190000, 400000
SIZE = 2000
STEP = WIDTH//SIZE


def faces(folder):
    with (folder/'_compiledMesh.pak').open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for entry in archive(data):
            name = entry[0].lower()
            if '_landscape_cell_' not in name or not name.endswith('.xnvmsh'):
                continue
            raw = unpack(data, entry)
            pos = 64
            for _ in range(u32(raw, 60)):
                size = u32(raw, pos)
                xyz, indices, _ = physics_arrays(raw[pos+8:pos+8+size])
                pos += 8+size
                tri = np.rint(xyz[indices]*10)*10
                a, b, c = tri.transpose(1, 0, 2)
                up = np.cross(b-a, c-a)[:, 1] > 0
                if up.any():
                    yield tri[up]


def samples(triangles, x, z):
    a, b, c = triangles.transpose(1, 0, 2)
    dx, dz = x-a[:, 0], z-a[:, 2]
    bx, by, bz = (b-a).T
    cx, cy, cz = (c-a).T
    det = bx*cz-bz*cx
    u, v = (dx*cz-dz*cx)/det, (bx*dz-bz*dx)/det
    inside = (u >= -1e-5) & (v >= -1e-5) & (u+v <= 1.00001)
    return inside, a[:, 1]+u*by+v*cy


def rasterize(grid, triangles):
    x = (triangles[:, :, 0]-WEST)/STEP-0.5
    y = (NORTH-triangles[:, :, 2])/STEP-0.5
    left = np.maximum(0, np.ceil(x.min(1)).astype(int))
    top = np.maximum(0, np.ceil(y.min(1)).astype(int))
    w = np.maximum(0, np.minimum(SIZE, np.floor(x.max(1)).astype(int)+1)-left)
    h = np.maximum(0, np.minimum(SIZE, np.floor(y.max(1)).astype(int)+1)-top)
    # Test pixel centres within each bounding box in vector batches.
    area = w*h
    if not area.any():
        return
    if area.sum() > 300000 and len(area) > 1:
        half = len(area)//2
        rasterize(grid, triangles[:half])
        rasterize(grid, triangles[half:])
        return
    index = np.repeat(np.arange(len(area)), area)
    offset = np.arange(len(index)) - (np.cumsum(area)-area)[index]
    col = left[index]+offset % w[index]
    row = top[index]+offset // w[index]
    ok, heights = samples(triangles[index], WEST+(col+.5)*STEP, NORTH-(row+.5)*STEP)
    np.maximum.at(grid, (row[ok], col[ok]), heights[ok])


def relief(grid):
    height = np.nan_to_num(grid, neginf=-2500)/100
    y, x = np.gradient(height, STEP/100)
    shade = np.clip((.8+.6*x+.45*y)/np.sqrt(1+x*x+y*y), -.3, 1)
    north = NORTH-np.arange(SIZE)[:, None]*STEP
    palette = np.array([[76, 134, 141], [125, 177, 174], [217, 210, 156], [149, 181, 124],
                        [112, 155, 112], [95, 134, 100], [150, 152, 120], [196, 189, 154],
                        [238, 234, 213], [253, 250, 234]])
    levels = [-30, -0.5, 0, 12, 50, 90, 150, 200, 245, 300]
    rgb = np.stack([np.interp(height, levels, channel) for channel in palette.T], axis=2).astype('f')
    land = height >= 0
    south = np.clip((-north-32000)/30000, 0, 1)*land
    rgb += south[:, :, None]*[64, 21, -6]
    snow = np.clip((north-75000)/30000, 0, 1)*np.clip((height-110)/75, 0, 1)
    rgb += snow[:, :, None]*[34, 41, 52]
    rgb *= np.where(land, .57+.56*shade, 1)[:, :, None]
    rgb[~np.isfinite(grid)] = palette[0]
    out = BytesIO()
    Image.fromarray(rgb.clip(0, 255).astype('uint8')).save(out, format='PNG', compress_level=2)
    return out.getvalue()


class Terrain:
    def __init__(self, folder):
        self.cells = []
        grid = np.full((SIZE, SIZE), -np.inf, dtype='f')
        for triangles in faces(folder):
            low, high = triangles.min((0, 1)), triangles.max((0, 1))
            self.cells.append((low, high, triangles))
            rasterize(grid, triangles)
        check(self.cells, 'Nie znaleziono siatki powierzchni świata.')
        self.grid = grid
        self.png = relief(grid)

    def patch(self, x, z, stride=1):
        check(stride in (1, 2, 4) and WEST <= x <= WEST+WIDTH and NORTH-WIDTH <= z <= NORTH,
              'Wybierz obszar wewnątrz mapy.')
        col = int((x-WEST)//STEP)
        row = int((NORTH-z)//STEP)
        xs = np.arange(col-32*stride, col+32*stride+1, stride)
        zs = np.arange(row-32*stride, row+32*stride+1, stride)
        xs = xs[(xs >= 0) & (xs < SIZE)]
        zs = zs[(zs >= 0) & (zs < SIZE)]
        heights = self.grid[np.ix_(zs, xs)]
        check(np.isfinite(heights).any(), 'Brak geometrii terenu w tym obszarze.')
        return dict(x=(WEST+(xs+.5)*STEP).tolist(), z=(NORTH-(zs+.5)*STEP).tolist(),
                    heights=np.where(np.isfinite(heights), heights.round(), None).tolist())

    def ground(self, x, z):
        heights = []
        for lo, hi, triangles in self.cells:
            if lo[0] <= x <= hi[0] and lo[2] <= z <= hi[2]:
                ok, values = samples(triangles, x, z)
                if ok.any():
                    heights.append(float(values[ok].max()))
        return round(max(heights)) if heights else None


@lru_cache(maxsize=1)
def terrain(folder):
    return Terrain(folder)
