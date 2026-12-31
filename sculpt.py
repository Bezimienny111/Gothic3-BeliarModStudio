"""Height brushes on the main world's paired visual and PhysX landscape cells."""
import hashlib
import re
import struct
import subprocess
from pathlib import Path

import numpy as np

from formats import check, genome, u32
from meshes import MeshLibrary

COOKER = Path(__file__).with_name('build')/'terrain_cook.exe'
STREAM = re.compile(b'\0\0\0\1\0\1')


def validate(actions):
    check(isinstance(actions, list) and len(actions) <= 2000, 'Limit projektu to 2000 odbić pędzla.')
    for b in actions:
        if isinstance(b, dict) and b.get('mode') == 'mesh':
            from landscape import validate_patch
            validate_patch(b)
            continue
        if isinstance(b, dict) and b.get('mode') == 'image':
            from textures import custom_image
            custom_image(b)
            continue
        check(isinstance(b, dict) and b.get('mode') in ('raise', 'lower', 'level', 'restore'),
              'Nieznany pędzel terenu.')
        for key, lo, hi in (('x', -1e6, 1e6), ('z', -1e6, 1e6), ('y', -1e6, 1e6),
                            ('target', -1e6, 1e6), ('radius', 100, 3000), ('power', 1, 100)):
            check(type(b.get(key)) in (int, float) and lo <= b[key] <= hi,
                  'Nieprawidłowa wartość pędzla terenu · '+key)
        if b['mode'] == 'level':
            check(abs(b['target']-b['y']) <= 500, 'Wybierz wysokość w odległości do 5 m od gruntu.')
    return actions


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def heights(points, actions, restore=None):
    # Same centimetres, vertical mask and smooth falloff as in sculpt.js.
    x, base, z = points.astype(float).T
    y = base.copy()
    if restore is not None:
        base = restore
    for b in actions:
        d = np.hypot(x-b['x'], z-b['z']) / b['radius']
        mask = (d < 1) & (np.abs(y-b['y']) < 1000)
        if not mask.any():
            continue
        old = y[mask]
        weight = smooth((1-d[mask])*1.5)*smooth(2-np.abs(old-b['y'])/500)
        mode = b['mode']
        if mode in ('raise', 'lower'):
            delta = b['power'] if mode == 'raise' else -b['power']
        else:
            target = base[mask] if mode == 'restore' else b['target']
            delta = (target-old)*b['power']/100
        y[mask] = old+weight*delta
    return y


def orient(points, normals, tangents, changed, actions):
    # Transform tangents by the deformation Jacobian and normals by its cofactor.
    xyz = points[changed].astype(float)
    dx, dy, dz = [(heights(xyz+d, actions)-heights(xyz-d, actions))/2 for d in np.eye(3)]
    for vectors in (normals, tangents):
        x, y, z = vectors[changed].astype(float).T
        if vectors is normals:
            x, z = x*dy-y*dx, z*dy-y*dz
        else:
            y = x*dx+y*dy+z*dz
        values = np.column_stack((x, y, z))
        lengths = np.linalg.norm(values, axis=1)
        vectors[changed] = values/np.where(lengths > 1e-8, lengths, 1)[:, None]


def expand_spheres(out, index_stream, tree, displacement):
    # Each node contains a sphere, the first face and the size of its subtree.
    # Keep the original spatial partition, conservatively enclosing moved triangles.
    count = u32(out, tree+15)
    order = tree+19+count*24
    total = u32(out, index_stream+7)//3
    check(0 < count <= 100000 and u32(out, order+1) == total, 'Nieznany podział powierzchni XCMSH.')
    triangles = np.frombuffer(out, '<u4', total*3, index_stream+11).reshape(total, 3)
    permutation = np.frombuffer(out, '<u4', total, order+5)
    movement = displacement[triangles].max(axis=1)[permutation]
    nodes = np.frombuffer(out, dtype='<4f4,<u4,<u4', count=count, offset=tree+19)
    first = np.append(nodes['f1'], total)
    after = np.arange(count)+nodes['f2']
    check(np.all(after <= count) and np.all(np.diff(first) >= 0), 'Uszkodzone granice części XCMSH.')
    for i, start in enumerate(first[:-1]):
        extra = movement[start:first[after[i]]].max(initial=0)
        if extra:
            nodes['f0'][i, 0] += extra


def visual_mesh(raw, actions):
    end, _, _ = genome(raw)
    check(raw[87:91] == b'\x23\0\x1e\0', 'Nieobsługiwana wersja terenu XCMSH.')
    out = bytearray(raw)
    seq = [m.start()-1 for m in STREAM.finditer(raw, 103, end)
           if raw[m.start()-1] in (0, 1, 3, 64) and 0 < u32(raw, m.start()+6) < 500000]
    count = u32(raw, 99)
    check(0 < count <= 2048 and len(seq) == 4*count, 'Niepełna geometria terenu.')
    bounds = []
    touched = set()
    for j in range(count):
        p, normal, vertex, tangent = offsets = seq[4*j:4*j+4]
        n = u32(raw, vertex+7)
        check([raw[i] for i in offsets] == [0, 3, 1, 64] and raw[p-40:p-37] == b'\x05\0\xd2'
              and u32(raw, normal+7) == n == u32(raw, tangent+7) and tangent+11+12*n <= end,
              'Nieznany układ strumieni terenu.')
        normals, xyz, tangents = [np.frombuffer(out, '<f4', n*3, pos+11).reshape(-1, 3)
                                  for pos in (normal, vertex, tangent)]
        new_y = heights(xyz, actions).astype('<f4')
        changed = new_y != xyz[:, 1]
        if changed.any():
            touched.add(j)
            orient(xyz, normals, tangents, changed, actions)
            expand_spheres(out, p, tangent+11+12*n, np.abs(new_y-xyz[:, 1]))
            xyz[:, 1] = new_y
            struct.pack_into('<6f', out, p-34, *xyz.min(0), *xyz.max(0))
        bounds.append(struct.unpack_from('<6f', out, p-34))
    if touched:
        struct.pack_into('<6f', out, 49, *np.min(bounds, axis=0)[:3], *np.max(bounds, axis=0)[3:])
    return bytes(out), bounds, touched


def physics_arrays(chunk):
    flags = u32(chunk, 12)
    check(chunk.startswith(b'NXS\x01MESH') and flags in (9, 11, 17, 19, 1, 3),
          'Nieznany format kolizji PhysX.')
    n, t = struct.unpack_from('<II', chunk, 28)
    check(0 < n <= 500000 and 0 < t <= 500000, 'Nieprawidłowa wielkość siatki PhysX.')
    points = np.frombuffer(chunk, '<f4', n*3, 36).reshape(n, 3)
    dtype = 'u1' if flags & 8 else '<u2' if flags & 16 else '<u4'
    indices = np.frombuffer(chunk, dtype, t*3, 36+points.nbytes).reshape(t, 3)
    materials = np.frombuffer(chunk, '<u2', t, 36+points.nbytes+indices.nbytes)
    check(indices.max() < n and np.isfinite(points).all(), 'Uszkodzona geometria PhysX.')
    return points, indices, materials


def faces(points, indices, materials):
    # Cooking can reorder triangles. Compare their actual geometry and surface types.
    return sorted((face.tobytes(), int(material)) for face, material in zip(points[indices], materials))


def cook(dll, parts):
    check(COOKER.is_file() and dll.is_file(), 'Brak build/terrain_cook.exe lub NxCooking.dll gry.')
    payload = bytearray()
    for points, indices, materials in parts:
        payload.extend(struct.pack('<II', len(points), len(indices)))
        payload.extend(points.tobytes())
        payload.extend(indices.astype('<u4').tobytes())
        payload.extend(materials.tobytes())
    try:
        proc = subprocess.run([str(COOKER), str(dll)], input=payload, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError('Nie można przebudować kolizji terenu.') from exc
    check(proc.returncode == 0, f'NxCooking odmówił przebudowy kolizji (kod {proc.returncode}).')
    pos = 0
    for part in parts:
        size = u32(proc.stdout, pos)
        chunk = proc.stdout[pos+4:pos+4+size]
        check(len(chunk) == size and faces(*physics_arrays(chunk)) == faces(*part),
              'Przebudowa zmieniła trójkąty lub materiały kolizji. Zmniejsz siłę pędzla.')
        yield chunk
        pos += 4+size


def collision_mesh(raw, actions, bounds, touched, dll):
    end, _, _ = genome(raw)
    count = u32(raw, 60)
    check(count == len(bounds) and u32(raw, 29) == end-33, 'Niezgodna para siatek terenu.')
    pos = 64
    chunks, updated = [], {}
    for j in range(count):
        size, = struct.unpack_from('<Q', raw, pos)
        chunk = raw[pos+8:pos+8+size]
        chunks.append(chunk)
        pos += 8+size
        points, indices, materials = physics_arrays(chunk)
        xyz = points.astype(float)*100
        new_y = heights(xyz, actions)
        if np.any(new_y != xyz[:, 1]):
            points = points.copy()
            points[:, 1] = new_y/100
            updated[j] = points, indices, materials
        limits = np.r_[points.min(0), points.max(0)]*100
        check(np.max(np.abs(limits-bounds[j])) < .5, 'Obrys kolizji odbiega od modelu o co najmniej 5 mm.')
    check(end-pos == 35+28*count and u32(raw, pos+2) == pos-64-8*count,
          'Nieznana tabela kolizji terenu.')
    check(touched <= updated.keys(), 'Brak pasujących wierzchołków kolizji.')
    for j, chunk in zip(updated, cook(dll, updated.values())):
        chunks[j] = chunk
    out = bytearray(raw[:64])
    for chunk in chunks:
        out.extend(struct.pack('<Q', len(chunk)))
        out.extend(chunk)
    delta = len(out)-pos
    out.extend(raw[pos:])
    for offset in (10, 29, pos+delta+2):
        struct.pack_into('<I', out, offset, u32(out, offset)+delta)
    for j in updated:
        struct.pack_into('<6f', out, pos+delta+30+j*24, *bounds[j])
    genome(out)
    return bytes(out)


def affected_cells(lib, actions):
    for lo, hi, name in lib.landscape_cells():
        nearby = [b for b in actions if b.get('cell') == name or
                  (b['mode'] not in ('mesh', 'image') and lo[0]-b['radius'] <= b['x'] <= hi[0]+b['radius']
                   and lo[2]-b['radius'] <= b['z'] <= hi[2]+b['radius'])]
        if nearby:
            yield name, nearby


def cells(catalog, actions):
    if not hasattr(catalog, 'meshes'):
        catalog.meshes = MeshLibrary(catalog)
    lib = catalog.meshes
    for name, nearby in affected_cells(lib, actions):
        physical = name[:-6]+'.xnvmsh'
        check(physical in lib.files, 'Brak kolizji dla '+name)
        yield [(lib.resource_path(k), lib.read(k)) for k in (name, physical)], nearby


def sources(catalog, actions):
    from terrain_checks import edited_lightmaps
    result = {path: hashlib.sha256(raw).hexdigest()
              for pair, _ in cells(catalog, actions) for path, raw in pair}
    for path, raw in edited_lightmaps(catalog, actions).items():
        result[path] = hashlib.sha256(raw).hexdigest()
    return result


def export(catalog, actions, original_sources=None):
    if original_sources:
        for path, digest in sources(catalog, actions).items():
            check(path not in original_sources or original_sources[path] == digest,
                  'Zmieniona siatka źródłowa. Przywróć wersję z projektu · '+path)
    files = {}
    custom = {b['name'] for b in actions if b['mode'] == 'image'}
    pending = {b['cell'] for b in actions if b['mode'] == 'mesh'}
    for ((name, raw), (physical, collision)), nearby in cells(catalog, validate(actions)):
        try:
            cell = Path(name).name.lower()
            if cell in pending:
                from landscape import rebuild
                files[name], files[physical] = rebuild(catalog, raw, collision, nearby, custom)
                pending.remove(cell)
                continue
            visual, bounds, touched = visual_mesh(raw, nearby)
            if touched:
                files[name] = visual
                files[physical] = collision_mesh(collision, nearby, bounds, touched, catalog.game/'NxCooking.dll')
        except (ValueError, struct.error, IndexError) as exc:
            raise ValueError(f'{name} · {exc}') from exc
    check(not pending, 'Brak komórki terenu w aktywnych źródłach.')
    check(files or custom, 'Pędzel nie zmienił żadnego wierzchołka. Zwiększ promień lub wycofaj zmiany terenu.')
    return files
