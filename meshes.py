"""Read local XCMSH vertex and triangle streams. No assets are written to disk."""
import base64
from functools import lru_cache
import mmap
from pathlib import Path
import re
import struct
import zlib

import numpy as np

from formats import archive, check, genome, layer_series, u32, unpack


def encoded(values):
    return base64.b64encode(values.tobytes()).decode('ascii')


def streams(raw, *, lighting_groups=None, light_surfaces=None):
    header = raw.find(b'\x23\0\x1e\0', 40, 300)
    if header < 0:
        # Mesh version 1 has a shorter property header than version 30.
        first = raw.index(b'\x23\0\x01\0', 40, 300)+14
    else:
        first = header+16
    count = u32(raw, first-4)
    check(0 < count <= 2048, 'Nieobsługiwana liczba części modelu')
    arrays = {0:[],1:[]}
    if lighting_groups is not None:
        arrays[3] = []
        arrays[73] = []
        ends = []
    # Stream order varies between inline and Genome resources.
    for match in re.compile(b'\0\0\0\1\0\1').finditer(raw, first):
        pos = match.start()-1
        kind = raw[pos]
        if kind not in arrays:
            continue
        n = u32(raw, pos+7)
        if not 0 < n < 500000 or (not kind and n % 3):
            continue
        width = 2 if kind==73 else 3 if kind else 1
        array = np.frombuffer(raw, '<f4' if kind else '<u4', n*width, pos+11)
        arrays[kind].append(array)
        if kind==73:
            ends.append(pos+11+array.nbytes)
    check(len(arrays[0]) == len(arrays[1]) == count, 'Niepełne strumienie modelu')
    indices = []
    offset = 0
    for faces, vertices in zip(arrays[0],arrays[1]):
        check(faces.max() < vertices.size//3 and np.isfinite(vertices).all() and np.abs(vertices).max() < 1000000,
              'Nieprawidłowa geometria')
        indices.append(faces+offset)
        offset += vertices.size//3
    if lighting_groups is not None:
        check([v.size//3 for v in arrays[1]]==[n.size//3 for n in arrays[3]]==lighting_groups,
              'XLMP · inconsistent model streams.')
        normals = np.concatenate(arrays[3]).reshape(-1,3)
        check(np.isfinite(normals).all(),'XLMP · invalid model normals.')
        mapped = None
        if [v.size//2 for v in arrays[73]]==lighting_groups:
            uv = np.concatenate(arrays[73]).reshape(-1,2)
            mapped = (uv>=0).all(1)
            check(np.isfinite(uv).all() and (mapped|(uv==-1).all(1)).all(),'XLMP · invalid object coordinates.')
            if light_surfaces is not None:
                for faces,coords,end in zip(arrays[0],arrays[73],ends):
                    light_surfaces.append((faces.reshape(-1,3),coords.reshape(-1,2),end))
        return np.concatenate(arrays[1]).reshape(-1,3),normals,mapped
    return np.concatenate(arrays[1]), np.concatenate(indices)


STREAM = re.compile(rb'[\x00\x01\x03\x04\x05\x0c\x0f\x12\x15\x40\x49]\x00\x00\x00\x01\x00\x01')


def material_parts(raw):
    """Read XCMSH submeshes in file order with material names and original vertex streams."""
    from landscape import WIDTH
    widths = {**WIDTH, 73: 2}
    # Some CP files store material strings inline. Simplification data between
    # submeshes has variable size, so validate the complete set of stream headers.
    inline = not raw.startswith(b'GENOMFLE')
    end, names = (len(raw), []) if inline else genome(raw)[:2]
    h = raw.index(b'#\0\x1e\0',40,300)
    total = u32(raw,h+12)
    start = h+16
    found = 0
    for hit in STREAM.finditer(raw, start, end):
        p = hit.start()
        if p < start+40 or not 4 <= u32(raw,p-4) <= 12:
            continue
        if inline:
            q = raw.rfind(b'.xshmat', max(start,p-16), p)
            if q != p-11:
                continue
            name_start = next((k for k in reversed(range(max(start+34,p-180),q))
                               if int.from_bytes(raw[k:k+2],'little') == p-k-6), None)
            if name_start is None:
                continue
            name = Path(raw[name_start+2:p-4].decode('latin1')).name
        else:
            index = int.from_bytes(raw[p-6:p-4],'little')
            if index >= len(names) or not names[index].lower().endswith('.xshmat'):
                continue
            name = Path(names[index]).name
        a = {}
        for _ in range(u32(raw,p-4)):
            check(STREAM.match(raw,p), name)
            k, count = raw[p], u32(raw,p+7)
            check(0 < count < 500000 and k not in a, name)
            dtype = '<u4' if k in (0,4,5) else '<f4'
            a[k] = np.frombuffer(raw,dtype,count*widths[k],p+11).reshape(count,-1)
            p += 11+a[k].nbytes
        check({0,1,3,12,64} <= a.keys() and a[0].max() < len(a[1]), name)
        yield name, a
        start = p
        found += 1
    check(found == total, f'XCMSH {found}/{total}')


def geometry(raw):
    return [encoded(a) for a in streams(raw)]


class MeshLibrary:
    def __init__(self, catalog, stem='_compiledMesh'):
        self.files = {}
        self.overrides = {}
        self.game = catalog.game
        self.loose = {}
        folder = catalog.game/'Data'
        paths = []
        for ext in layer_series(catalog.alternative):
            path = folder/(stem+'.'+ext)
            if path.exists():
                paths.append(path)
                for i in range(100):
                    patch = path.with_suffix(f'.{ext[0]}{i:02}')
                    if not patch.exists():
                        break
                    paths.append(patch)
        paths.append(folder/stem)
        for mod,folder in getattr(catalog,'packages',[(m,catalog.game/'Mods'/m) for m in catalog.selected]):
            for ext in ['m0x'] + (['n0x'] if catalog.alternative else []):
                path = folder/(stem+'.'+ext)
                if path.exists():
                    paths.append(path)
            paths.append(folder/stem)
        for path in paths:
            if not path.is_file():
                for loose in path.rglob('*'):
                    if loose.is_file():
                        self.loose[loose] = loose.relative_to(path).as_posix()
                        self.register(loose.name.lower(),loose,None)
                continue
            with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                for entry in archive(data):
                    name = Path(entry[0]).name.lower()
                    if entry[5] & 0x8000:
                        self.files.pop(name, None)
                        self.overrides.pop(name,None)
                    else:
                        self.register(name,path,entry)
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

    def resource_path(self,name):
        path,entry = self.files[name]
        return entry[0] if entry else self.loose[path]

    def register(self,name,path,entry):
        if name in self.files and name.endswith(('.xcmsh','.xnvmsh','.xlmp','.secdat')):
            self.overrides.setdefault(name,[]).append(self.files[name])
        self.files[name] = path,entry

    def sources(self,name):
        if name not in self.overrides:
            return []
        result = []
        previous = None
        for path,entry in [*self.overrides[name],self.files[name]]:
            data = self.read_entry(path,entry)
            source = path.relative_to(self.game).as_posix()
            if previous==data:
                result[-1] = source
            else:
                result.append(source)
            previous = data
        return result if len(result)>1 else []

    def read(self, name):
        return self.read_entry(*self.files[name])

    @staticmethod
    def read_entry(path,entry):
        if entry is None:
            return path.read_bytes()
        with path.open('rb') as f:
            f.seek(entry[1])
            return unpack(f.read(entry[2]), (entry[0], 0, *entry[2:]))

    def mesh_name(self,name):
        if name.endswith('.xlmsh'):
            refs = re.findall(rb'[\w. -]+\.xcmsh', self.read(name), re.I)
            name = next((r.decode('latin1').lower() for r in refs if r.decode('latin1').lower() in self.files),None)
            check(name,'Missing XCMSH reference.')
        return name

    def load(self, name):
        try:
            return geometry(self.read(self.mesh_name(name)))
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
            key = kind, name.lower() if kind in ('item','point') else model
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
    # FreePoint has a large interaction volume, not a physical obstacle.
    valid = kind!='point' and all(abs(v) < 1000000 for v in bounds) and all(a <= b for a,b in zip(bounds, bounds[3:]))
    return dict(uid=uid, path=path, name=name, model=model, kind=kind, matrix=original,
                static=layer.static, scatter=index < 0, copyable=copyable,
                children=len(layer.children.get(index, ())), bounds=bounds if valid else None)
