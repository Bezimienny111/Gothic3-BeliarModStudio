"""Read local XCMSH vertex and triangle streams. No assets are written to disk."""
import base64
from functools import lru_cache
import mmap
from pathlib import Path
import re
import struct
import zlib

import numpy as np

from formats import archive, check, u32, unpack


def encoded(values):
    return base64.b64encode(values.tobytes()).decode('ascii')


def streams(raw):
    header = raw.find(b'\x23\0\x1e\0', 40, 300)
    if header < 0:
        # Mesh version 1 has a shorter property header than version 30.
        first = raw.index(b'\x23\0\x01\0', 40, 300)+14
    else:
        first = header+16
    count = u32(raw, first-4)
    check(0 < count <= 2048, 'Nieobsługiwana liczba części modelu')
    arrays = [[], []]
    # Stream order varies between inline and Genome resources.
    for match in re.compile(b'\0\0\0\1\0\1').finditer(raw, first):
        pos = match.start()-1
        kind = raw[pos]
        if kind > 1:
            continue
        n = u32(raw, pos+7)
        if not 0 < n < 500000 or (not kind and n % 3):
            continue
        array = np.frombuffer(raw, '<f4' if kind else '<u4', n*3 if kind else n, pos+11)
        arrays[kind].append(array)
    check(len(arrays[0]) == len(arrays[1]) == count, 'Niepełne strumienie modelu')
    indices = []
    offset = 0
    for faces, vertices in zip(*arrays):
        check(faces.max() < vertices.size//3 and np.isfinite(vertices).all() and np.abs(vertices).max() < 1000000,
              'Nieprawidłowa geometria')
        indices.append(faces+offset)
        offset += vertices.size//3
    return np.concatenate(arrays[1]), np.concatenate(indices)


def geometry(raw):
    return [encoded(a) for a in streams(raw)]


class MeshLibrary:
    def __init__(self, catalog, stem='_compiledMesh'):
        self.files = {}
        folder = catalog.game/'Data'
        paths = []
        for ext in ['pak', 'cpt', 'mod'] + (['nod'] if catalog.alternative else []):
            path = folder/(stem+'.'+ext)
            if path.exists():
                paths.append(path)
                for i in range(100):
                    patch = path.with_suffix(f'.{ext[0]}{i:02}')
                    if not patch.exists():
                        break
                    paths.append(patch)
        for mod in catalog.selected:
            for ext in ['m0x'] + (['n0x'] if catalog.alternative else []):
                path = catalog.game/'Mods'/mod/(stem+'.'+ext)
                if path.exists():
                    paths.append(path)
        for path in paths:
            with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                for entry in archive(data):
                    name = Path(entry[0]).name.lower()
                    if entry[5] & 0x8000:
                        self.files.pop(name, None)
                    else:
                        self.files[name] = path, entry
        if stem != '_compiledMesh' and (folder/stem).is_dir():
            for path in (folder/stem).rglob('*'):
                if path.is_file():
                    self.files[path.name.lower()] = path, None
        self.get = lru_cache(maxsize=256)(self.load)
        self.cells = None
        self.cell = lru_cache(maxsize=12)(self.read_cell)

    def read_cell(self, name):
        points, indices = streams(self.read(name))
        return points.reshape(-1, 3)[indices].reshape(-1, 3, 3)

    def landscape_cells(self):
        if self.cells is None:
            cells = []
            for name in self.files:
                if '_landscape_cell_' not in name or not name.endswith('.xcmsh'):
                    continue
                try:
                    raw = self.read(name)
                    bounds = struct.unpack_from('<6f', raw, 49 if raw.startswith(b'GENOMFLE') else 75)
                    cells.append((bounds[:3], bounds[3:], name))
                except (ValueError, OSError, zlib.error, struct.error):
                    continue
            self.cells = cells
        return self.cells

    def landscape(self, x, z, radius, named=False):
        for lo, hi, name in self.landscape_cells():
            if hi[0] < x-radius or lo[0] > x+radius or hi[2] < z-radius or lo[2] > z+radius:
                continue
            try:
                item = lo, hi, self.cell(name)
                yield (*item, name) if named else item
            except (ValueError, IndexError, OSError, zlib.error, struct.error):
                continue

    def read(self, name):
        path, entry = self.files[name]
        if entry is None:
            return path.read_bytes()
        with path.open('rb') as f:
            f.seek(entry[1])
            return unpack(f.read(entry[2]), (name, 0, *entry[2:]))

    def load(self, name):
        try:
            raw = self.read(name)
            if name.endswith('.xlmsh'):
                refs = re.findall(rb'[\w. -]+\.xcmsh', raw, re.I)
                name = next(r.decode('latin1').lower() for r in refs if r.decode('latin1').lower() in self.files)
                raw = self.read(name)
            return geometry(raw)
        except (ValueError, StopIteration, KeyError, IndexError, OSError, zlib.error, struct.error):
            return None


def region(catalog, surface, x, z, focus='', radius=6000, keep=()):
    check(radius in (3000, 6000, 10000) and abs(x) < 1000000 and abs(z) < 1000000, 'Nieprawidłowy obszar.')
    world = catalog.world
    requested = set(keep) | {focus} | world.moves.keys()
    requested.update(v['copyOf'] for v in world.moves.values() if 'copyOf' in v)
    if not hasattr(catalog, 'meshes'):
        catalog.meshes = MeshLibrary(catalog)
    objects, palette = [], {}
    sectors = {}
    needed = set()
    for uid, entry in world.area(x, z, radius, requested):
        path, index, name, xyz, model, kind, copyable = entry
        near = max(abs(x-xyz[0]), abs(z-xyz[2])) < radius
        if copyable and (index >= 0 or near):
            if path not in sectors:
                match = re.search(r'_x(-?\d+)y0z(-?\d+)_cstat',path,re.I)
                sectors[path] = bool(match and max(abs(x-int(match[1])), abs(z-int(match[2]))) > 5000)
            distance = (x-xyz[0])**2 + (z-xyz[2])**2
            key = kind, name.lower() if kind == 'item' else model
            rank = (sectors[path], distance)
            if key not in palette or rank < palette[key][0]:
                palette[key] = rank, (uid, name, model, kind, near, round(distance**.5/100))
        if not near and uid not in requested:
            continue
        objects.append(describe(world, uid, entry))
        if model and not model.endswith('.spt') and kind != 'grass':
            needed.add(model)
    scenery = []
    for model, pose in world.statics:
        if max(abs(x-pose[12]), abs(z-pose[14])) < radius+1000:
            scenery.append([model, pose])
            needed.add(model)
    ground = []
    radius += 5000
    visual = list(catalog.meshes.landscape(x, z, radius, named=True))
    surfaces = []
    for lo, hi, triangles, name in visual or ((*item, None) for item in surface.cells):
        if hi[0] < x-radius or lo[0] > x+radius or hi[2] < z-radius or lo[2] > z+radius:
            continue
        visible = ((triangles[:, :, 0].max(1) >= x-radius) & (triangles[:, :, 0].min(1) <= x+radius) &
                   (triangles[:, :, 2].max(1) >= z-radius) & (triangles[:, :, 2].min(1) <= z+radius))
        if visible.any():
            ground.append(triangles[visible])
            if visual:
                from landscape import attributes
                surfaces.append(attributes(catalog.meshes.read(name), name, visible))
    check(ground, 'Brak powierzchni w tym obszarze mapy.')
    return dict(objects=objects, scenery=scenery, palette=[row for _,row in palette.values()],
                floor=encoded(np.concatenate(ground)), meshes={k: catalog.meshes.get(k) for k in sorted(needed)},
                height=surface.ground(x,z), visual=bool(visual), surfaces=surfaces)


def describe(world, uid, entry=None):
    path, index, name, _, model, kind, copyable = entry or world.objects[uid]
    layer = world.layers[path]
    if index < 0:
        pose, local = layer.grid.pose(-index)
        original, bounds = pose.ravel().tolist(), local.ravel().tolist()
    else:
        at = layer.offsets[index]
        original = struct.unpack_from('<16f', layer.raw, at)
        bounds = struct.unpack_from('<6f', layer.raw, at+152)
    valid = all(abs(v) < 1000000 for v in bounds) and all(a <= b for a,b in zip(bounds, bounds[3:]))
    return dict(uid=uid, path=path, name=name, model=model, kind=kind, matrix=original,
                static=layer.static, scatter=index < 0, copyable=copyable,
                children=len(layer.children.get(index, ())), bounds=bounds if valid else None)
