"""World transforms for supported CP 1.75 dynamic layers, in centimetres."""
from collections import defaultdict
from pathlib import Path
import math
import re
import struct
import uuid

import numpy as np

from formats import check, u32
from native import guid

RECORD = re.compile(rb'\x40\0\x53\0[\0\1]')
IDENTITY = struct.pack('<16f', *np.eye(4).ravel())
SIMPLE_ITEM = {'eCVisualMeshDynamic_PS', 'eCRigidBody_PS', 'eCCollisionShape_PS',
               'gCItem_PS', 'gCInteraction_PS', 'eCIlluminated_PS'}


def mesh_pattern(names):
    if 'ResourceFilePath' in names and 'bCMeshResourceString' in names:
        return struct.pack('<HHHI', names.index('ResourceFilePath'), names.index('bCMeshResourceString'), 30, 2)


def resource(raw, names, pos):
    idx = int.from_bytes(raw[pos+10:pos+12], 'little')
    return names[idx].replace('\\', '/').split('/')[-1].lower() if idx < len(names) else ''


def matrix(raw, p):
    return np.frombuffer(raw, '<f4', 16, p).reshape(4, 4).astype(float)


def orientation(change, q=(0, 0, 0, 1)):
    """Apply rotations around world axes Y, X, Z in the same order as the preview."""
    x,y,z,w = q
    for axis in ('yaw','pitch','roll'):
        angle = math.radians(change.get(axis, 0))/2
        if not angle:
            continue
        c,s = math.cos(angle),math.sin(angle)
        if axis == 'yaw':
            x,y,z,w = c*x+s*z,c*y+s*w,c*z-s*x,c*w-s*y
        elif axis == 'pitch':
            x,y,z,w = c*x+s*w,c*y-s*z,c*z+s*y,c*w-s*x
        else:
            x,y,z,w = c*x-s*y,c*y+s*x,c*z+s*w,c*w-s*z
    return x,y,z,w


def rotation(q):
    x,y,z,w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y+w*z), 2*(x*z-w*y)],
                     [2*(x*y-w*z), 1-2*(x*x+z*z), 2*(y*z+w*x)],
                     [2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y)]])


def transform(original, change):
    delta = rotation(orientation(change)) * change['scale']
    out = original.copy()
    out[:3, :3] = original[:3, :3] @ delta
    out[3, :3] = change['xyz']
    return out, delta


def box(raw, offset):
    return np.frombuffer(raw, '<f4', 6, offset).reshape(2, 3).astype(float)


def transformed_bounds(raw,p,pose):
    local = box(raw,p+152)
    if not (local[0] <= local[1]).all():
        return local
    centre = local.mean(0) @ pose[:3, :3] + pose[3, :3]
    half = (local[1]-local[0])/2 @ np.abs(pose[:3, :3])
    return np.array([centre-half, centre+half])


def union(a, b):
    return np.array([np.minimum(a[0], b[0]), np.maximum(a[1], b[1])])


def set_bounds(data, p, bounds, tree):
    if not (bounds[0] <= bounds[1]).all():
        return
    offset, sphere = (128, 200) if tree else (176, 216)
    struct.pack_into('<6f', data, p+offset, *bounds.ravel())
    struct.pack_into('<4f', data, p+sphere, np.linalg.norm(bounds[1]-bounds[0])/2, *bounds.mean(0))


class DynamicLayer:
    static = False
    def __init__(self, raw):
        self.raw = raw
        self.end = u32(raw, 10)
        n = u32(raw, 148)
        self.links = self.end-8*n
        check(0 < n < 500000 and self.links > 152 and raw[self.end-8:self.end] == b'\xff'*8,
              'Nieznany nagłówek hierarchii')
        self.starts = [m.start() for m in RECORD.finditer(raw, 152, self.links)]
        check(len(self.starts) == n and self.starts[0] == 152, 'Nieznany układ rekordów')
        self.offsets = [start+48+20*raw[start+4] for start in self.starts]
        self.starts.append(self.links)
        self.children = defaultdict(list)
        self.parent = {}
        for a, b in struct.iter_unpack('<ii', raw[self.links:self.end-8]):
            check(0 <= a < b < n and b not in self.parent, 'Nieobsługiwana hierarchia obiektów')
            self.children[a].append(b)
            self.parent[b] = a

    def roots(self, names, objects):
        raw = self.raw
        named = {p: (name, xyz) for name, xyz, p in objects}
        pattern = mesh_pattern(names)
        for i, p in enumerate(self.offsets):
            if not i or p not in named:
                continue
            name, xyz = named[p]
            if name in ('RootEntity', 'Root') or not name.strip():
                continue
            parent = self.offsets[self.parent[i]]
            if raw[parent:parent+64] != IDENTITY or raw[p:p+64] != raw[p+64:p+128]:
                continue
            pos = p+257
            classes = set()
            end = self.starts[i+1]
            for _ in range(min(128, u32(raw, p+251))):
                if pos+19 > end or raw[pos:pos+6] != b'\1\0\1\1\0\1':
                    break
                idx = int.from_bytes(raw[pos+6:pos+8], 'little')
                if idx >= len(names):
                    break
                classes.add(names[idx])
                pos += u32(raw, pos+15)+25
            if pos-2 != end or not classes:
                continue
            if 'gCNPC_PS' in classes:
                kind = 'npc'
            elif 'gCItem_PS' in classes:
                kind = 'item'
            elif 'gCInventory_PS' in classes:
                kind = 'container'
            elif 'eCVisualMeshDynamic_PS' in classes:
                kind = 'prop'
            else:
                continue
            hit = raw.find(pattern, p+257, end) if pattern else -1
            model = resource(raw, names, hit) if hit >= 0 else ''
            copyable = kind == 'item' and not self.children.get(i) and classes <= SIMPLE_ITEM
            yield guid(raw[p-39:p-23]), (i, name, xyz, model, kind, copyable)

    def apply(self, edits):
        data = bytearray(self.raw)
        extra = bytearray()
        links = bytearray()
        ancestors = {}
        for index, uid, change in edits:
            p = self.offsets[index]
            origin = matrix(self.raw, p)
            pose, rotation = transform(origin, change)
            if change.get('copyOf'):
                start = self.starts[index]
                chunk = bytearray(self.raw[start:self.starts[index+1]])
                struct.pack_into('<16sI', chunk, p-start-39, uuid.UUID(uid).bytes_le, 0)
                tree = self.place(chunk, p-start, pose, True)
                extra.extend(chunk)
                links.extend(struct.pack('<ii', self.parent[index], len(self.offsets)+len(links)//8))
            else:
                def move(i):
                    at = self.offsets[i]
                    m = matrix(self.raw, at)
                    m[:3, :3] = m[:3, :3] @ rotation
                    m[3, :3] = (m[3, :3]-origin[3, :3]) @ rotation + pose[3, :3]
                    bounds = self.place(data, at, m, i == index)
                    for child in self.children.get(i, ()):
                        bounds = union(bounds, move(child))
                    set_bounds(data, at, bounds, True)
                    return bounds
                tree = move(index)
            i = index
            while i:
                i = self.parent[i]
                at = self.offsets[i]
                ancestors[i] = union(ancestors.get(i, box(data, at+128)), tree)
        for i, bounds in ancestors.items():
            set_bounds(data, self.offsets[i], bounds, True)
        if 0 in ancestors and not self.static:
            for at in (89, 124):
                struct.pack_into('<6f', data, at, *union(box(data, at), ancestors[0]).ravel())
        if extra:
            struct.pack_into('<I', data, 16 if self.static else 148, len(self.offsets)+len(links)//8)
            data[self.end-8:self.end-8] = links
            data[self.links:self.links] = extra
            struct.pack_into('<I', data, 10, self.end+len(extra)+len(links))
            if not self.static:
                struct.pack_into('<I', data, 39, u32(data, 10)-43)
        return data

    @staticmethod
    def place(data, p, pose, root):
        data[p:p+64] = pose.astype('<f4').tobytes()
        if root:
            data[p+64:p+128] = data[p:p+64]
        bounds = transformed_bounds(data,p,pose)
        set_bounds(data, p, bounds, False)
        set_bounds(data, p, bounds, True)
        return bounds


class World:
    def __init__(self):
        self.layers = {}
        self.objects = {}
        self.statics = []
        self.grids = {}
        self.moves = {}

    def index(self, path, raw, names, objects):
        layer = DynamicLayer(raw)
        for uid, entry in layer.roots(names, objects):
            self.objects[uid] = (path, *entry)
        self.layers[path] = layer

    def scenery(self, path, raw, names):
        from scenery import StaticLayer
        layer = StaticLayer(raw, names)
        self.layers[path] = layer
        for uid, entry in layer.roots(names, self.statics):
            self.objects[uid] = (path, *entry)
        if layer.grid:
            self.grids[layer.grid.key] = (path, layer.grid)

    def background(self, raw, names):
        pattern = mesh_pattern(names)
        if not pattern:
            return
        for match in re.finditer(re.escape(pattern), raw):
            p = match.start()-218
            if p < 0 or raw[p+60:p+64] != b'\0\0\x80?':
                continue
            name = resource(raw, names, match.start())
            m = struct.unpack_from('<16f', raw, p)
            if (name.endswith(('.xcmsh', '.xlmsh')) and m[3::4] == (0, 0, 0, 1)
                    and all(abs(v) < 1000000 for v in m)):
                self.statics.append((name, m))

    def plant(self, uid):
        key, _, part = uid.rpartition(':')
        check(key in self.grids, 'Brak źródłowej wersji siatki roślinności. Przywróć zestaw warstw użyty przy zapisie projektu.')
        path, grid = self.grids[key]
        return (path, *grid.entry(int(part)))

    def area(self, x, z, radius, requested=()):
        yield from self.objects.items()
        if radius > 22000:
            return
        plants = {uid for uid in requested if uid.startswith('v:')}
        for _, grid in self.grids.values():
            plants.update(grid.visible(x, z, radius))
        for uid in sorted(plants.difference(self.objects)):
            yield uid, self.plant(uid)

    def nature(self, x, z, radius, types):
        check(0 < radius and abs(x) < 1000000 and abs(z) < 1000000, 'Nieprawidłowy obszar.')
        wanted = {'tree', 'bush', 'rock', 'building'}.intersection(types)
        points = {}
        step = max(1, radius / 90)
        def add(uid, entry, xyz):
            _, _, name, _, _, kind, _ = entry
            if kind in wanted and abs(x-xyz[0]) < radius and abs(z-xyz[2]) < radius:
                cell = (kind, math.floor(xyz[0]/step), math.floor(xyz[2]/step))
                points[cell] = (uid, name, kind, [round(v, 2) for v in xyz])
        for uid, entry in self.area(x, z, radius):
            if uid not in self.moves:
                add(uid, entry, entry[3])
        for uid, change in self.moves.items():
            add(uid, self.objects[change.get('copyOf', uid)], change['xyz'])
        return list(points.values())

    def validate(self, moves, saved_sources=None):
        check(isinstance(moves, dict), 'Nieprawidłowa lista zmian świata.')
        saved = {path.replace('\\','/').casefold() for path in saved_sources or ()}
        for uid, change in moves.items():
            source = change.get('copyOf', uid)
            if source not in self.objects and source.startswith('v:'):
                self.objects[source] = self.plant(source)
            check(source in self.objects, 'Brak obiektu źródłowego w wybranych warstwach.')
            path, index, *_ = self.objects[source]
            layer = self.layers[path]
            if layer.static and saved:
                # Faction variants reuse GUIDs even when they live in different layers.
                check(path.replace('\\','/').casefold() in saved,
                      'Obiekt jest teraz w innej warstwie świata. Przywróć ustawienia sektorów i modów projektu. · '
                      +source+' · '+path)
            if layer.static and index >= 0:
                original = matrix(layer.raw, layer.offsets[index])
                check(abs(np.linalg.det(original[:3,:3])) > 1e-10, 'Nie można zmienić obiektu o zerowej skali.')
            if 'copyOf' in change:
                check(uid not in self.objects,
                      'GUID kopii już istnieje w świecie. Sprawdź, czy projekt jest już zainstalowany. '
                      'Do edycji wybierz źródła sprzed wdrożenia. · '+uid)
                check(self.objects[source][-1] and str(uuid.UUID(uid)) == uid,
                      'Nie można skopiować tego obiektu.')
            check(isinstance(change['xyz'], list) and len(change['xyz']) == 3
                  and all(type(v) in (float, int) and abs(v) < 1000000 for v in change['xyz'])
                  and type(change['scale']) in (float, int) and 0.1 <= change['scale'] <= 5
                  and 'yaw' in change and all(type(change.get(axis, 0)) in (float, int)
                      and abs(change.get(axis, 0)) <= 3600 for axis in ('yaw', 'pitch', 'roll')),
                  'Sprawdź współrzędne, obrót i skalę (0,1–5).')
            if self.objects[source][5] == 'npc':
                check(not change.get('pitch') and not change.get('roll'), 'Postać można obracać tylko wokół osi Y.')
            if self.objects[source][5] == 'point':
                check(change['scale']==1 and not change.get('pitch') and not change.get('roll'),
                      'Punkt rutyny dopuszcza tylko przesunięcie i obrót wokół osi Y.')

    def sync(self, moves, locations):
        for uid in self.moves.keys() | moves.keys():
            if uid not in self.objects:
                continue
            path, index, _, point, *_ = self.objects[uid]
            layer = self.layers[path]
            if layer.static:
                continue
            original = struct.unpack_from('<3f', layer.raw, layer.offsets[index]+48)
            point[:] = moves[uid]['xyz'] if uid in moves else [round(v, 3) for v in original]
        self.moves = moves
        result = locations.copy()
        for change in moves.values():
            if 'copyOf' in change:
                path, _, name, *_ = self.objects[change['copyOf']]
                if self.layers[path].static:
                    continue
                key = name.lower()
                result[key] = [*result.get(key, ()), [change['xyz'], Path(path).name, 'Projekt']]
        return result

    def grouped(self):
        groups = defaultdict(list)
        for uid, change in self.moves.items():
            path, index, *_ = self.objects[change.get('copyOf', uid)]
            groups[path].append((index, uid, change))
        return groups
