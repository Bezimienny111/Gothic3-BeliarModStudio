"""Editable terrain triangles. Project indices refer to the unmodified cell in archive order."""
from collections import defaultdict
import re
import struct
import numpy as np

from formats import check, genome, u32
from meshes import encoded, streams
from textures import database, resource_table

WIDTH = {0: 1, 1: 3, 3: 3, 4: 1, 5: 1, 12: 2, 15: 2, 18: 2, 21: 2, 64: 3}


def parts(raw):
    end, names, _ = genome(raw)
    check(raw[87:91] == b'\x23\0\x1e\0', 'Nieobsługiwana wersja terenu.')
    pos = 103
    for _ in range(u32(raw, 99)):
        header = raw[pos:pos+40]
        name = names[struct.unpack_from('<H', header, 34)[0]]
        pos += 40
        arrays = {}
        for _ in range(u32(header, 36)):
            k, n = raw[pos], u32(raw, pos+7)
            check(k in WIDTH and 0 < n < 500000 and raw[pos+1:pos+7] == b'\0\0\0\1\0\1',
                  'Nieznany strumień terenu.')
            dtype = '<u4' if k in (0, 4, 5) else '<f4'
            values = np.frombuffer(raw, dtype, n*WIDTH[k], pos+11).reshape(n, WIDTH[k])
            arrays[k] = values
            pos += 11+values.nbytes
        pos += 19+24*u32(raw, pos+15)
        pos += 5+4*u32(raw, pos+1)
        check(pos <= end and {0, 1, 3, 12, 64} <= arrays.keys(), 'Uszkodzona geometria terenu.')
        yield header, name, arrays
    check(pos == end, 'Nieznane zakończenie siatki terenu.')


def attributes(raw, name, visible):
    uv, materials, tags = [], [], []
    for _, mat, arrays in parts(raw):
        idx = arrays[0].reshape(-1, 3)
        materials.append(mat.lower())
        tags.append(np.full(len(idx), len(materials)-1, dtype='<u2'))
        uv.append(arrays[12][idx])
    return dict(cell=name, materials=materials, ids=encoded(np.flatnonzero(visible).astype('<u4')),
                uv=encoded(np.concatenate(uv)[visible]), tags=encoded(np.concatenate(tags)[visible]))


def validate_patch(b):
    check(re.fullmatch(r'g3_(myrtana|nordmar|varant)_landscape_cell_\d+\.xcmsh', b.get('cell', '')),
          'Nieznana komórka terenu.')
    check(isinstance(b.get('faces'), dict) and b['faces'], 'Brak zmienionych trójkątów.')
    for key, group in b['faces'].items():
        check(key.isdecimal() and len(key) <= 7 and isinstance(group, list) and len(group) <= 256,
              'Nieprawidłowy podział trójkąta.')
        for face in group:
            check(isinstance(face, dict) and re.fullmatch(r'[\w.-]+\.xshmat', face.get('m', ''))
                  and type(face.get('s')) is int and 0 <= face['s'] <= 255, 'Nieznany materiał.')
            for attr, count in (('p', 9), ('uv', 6)):
                arr = face.get(attr)
                check(isinstance(arr, list) and len(arr) == count and
                      all(type(v) in (float, int) and abs(v) < 1000000 for v in arr),
                      'Niepoprawne współrzędne siatki.')


def sphere_tree(triangles):
    # Preorder nodes store the first triangle in the permutation and their subtree size.
    order, nodes = [], []
    centers = triangles.mean(axis=1)

    def visit(ids):
        points = triangles[ids].reshape(-1, 3)
        center = (points.min(0)+points.max(0))/2
        radius = np.linalg.norm(points-center, axis=1).max()+.05
        start, node = len(order), len(nodes)
        nodes.append(None)
        if len(ids) <= 12:
            order.extend(ids)
        else:
            axis = np.ptp(centers[ids], axis=0).argmax()
            for chunk in np.array_split(ids[np.argsort(centers[ids, axis])], 4):
                visit(chunk)
        nodes[node] = struct.pack('<4fII', radius, *center, start, len(nodes)-node)

    visit(np.arange(len(triangles)))
    return (b'\1\0\0\0\0'*3+struct.pack('<I', len(nodes))+b''.join(nodes)
            +struct.pack('<BI', 1, len(order))+np.asarray(order, '<u4').tobytes())


def normalize(values):
    return values/np.maximum(np.linalg.norm(values, axis=-1, keepdims=True), 1e-10)


def orient_faces(tri, normals, tangents, changed):
    a, b, c = tri.transpose(1, 0, 2)
    face = np.cross(b-a, c-a)
    check(np.all(np.linalg.norm(face[changed], axis=1) > .001), 'Zerowe pole trójkąta. Cofnij ostatnie przesunięcie.')
    face *= np.where((face*normals.mean(axis=1)).sum(axis=1) < 0, -1, 1)[:, None]
    _, keys = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    keys = keys.reshape(-1, 3)
    sums = np.zeros((keys.max()+1, 3))
    np.add.at(sums, keys, face[:, None, :])
    mask = np.isin(keys, keys[changed])
    n = normalize(sums[keys[mask]])
    t = tangents[mask]
    normals[mask] = n
    tangents[mask] = normalize(t-(t*n).sum(axis=1)[:, None]*n)


def build_part(header, name_index, arrays, corners, tri, uv, changed):
    attrs = {kind: data[corners] for kind, data in arrays.items() if kind}
    attrs[1], attrs[12] = tri, uv
    orient_faces(tri, attrs[3], attrs[64], changed)
    # Weld only identical complete vertex records. Keep UV seams and hard normals.
    records = np.concatenate([a.reshape(len(tri)*3, -1).view('<u4') for a in attrs.values()], axis=1)
    _, keep, indices = np.unique(records, axis=0, return_index=True, return_inverse=True)
    indices = indices.reshape(-1, 3).astype('<u4')
    check(indices.size < 500000 and len(keep) < 500000, 'Przekroczono rozmiar części XCMSH.')
    out = bytearray(header)
    bounds = [*tri.min(axis=(0, 1)), *tri.max(axis=(0, 1))]
    struct.pack_into('<6f', out, 6, *bounds)
    struct.pack_into('<H', out, 34, name_index)
    for k in arrays:
        values = indices.ravel() if k == 0 else attrs[k].reshape(-1, WIDTH[k])[keep]
        out.extend(struct.pack('<IHBI', k, 1, 1, len(values)))
        out.extend(values.tobytes())
    out.extend(sphere_tree(tri))
    points, inverse = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    physics = (points/np.float32(100), inverse.reshape(-1, 3).astype('<u4'), np.ones(len(tri), '<u2'))
    return out, bounds, physics


def build_physics(raw, groups, dll):
    from sculpt import cook
    end, _, _ = genome(raw)
    old = u32(raw, 60)
    tail = end-35-old*28
    check(raw[tail:tail+2] == b'\x1e\0', 'Nieznana wersja tabeli XNVMSH.')
    n = len(groups)
    out = bytearray(raw[:60])+struct.pack('<I', n)
    chunks = list(cook(dll, [g[2] for g in groups]))
    check(len(chunks) == n, 'Niepełny wynik przebudowy kolizji.')
    for chunk in chunks:
        out.extend(struct.pack('<Q', len(chunk))+chunk)
    out.extend(struct.pack('<HI', 30, sum(map(len, chunks)))+raw[tail+6:tail+30])
    for _, bounds, _, _ in groups:
        out.extend(struct.pack('<6f', *bounds))
    out.extend(struct.pack('<BI', 0, n))
    for group in groups:
        out.extend(struct.pack('<I', group[3]))
    struct.pack_into('<I', out, 10, len(out))
    struct.pack_into('<I', out, 29, len(out)-33)
    out.extend(raw[end:])
    genome(out)
    return bytes(out)


def rebuild(catalog, raw, collision, actions, custom):
    from sculpt import heights
    db = database(catalog)
    end, names, tail = genome(raw)
    surfaces = struct.unpack_from('<'+'I'*u32(collision, 60), collision, u32(collision, 10)-4*u32(collision, 60))
    patches = {}
    for step, action in enumerate(actions):
        if action['mode'] == 'mesh':
            patches.update({int(i): (step, group) for i, group in action['faces'].items()})
    brushes = [(i, b) for i, b in enumerate(actions) if b['mode'] != 'mesh']
    groups, offset = [], 0
    for part, (header, mat, arrays) in enumerate(parts(raw)):
        ids = arrays[0].reshape(-1, 3)
        values = defaultdict(list)
        for i in range(len(ids)):
            if offset+i not in patches:
                values[mat, surfaces[part]].append((i, None, -1))
                continue
            step, replacements = patches[offset+i]
            for f in replacements:
                check(f['m'] in db.surfaces or f['m'] in custom, 'Brak materiału '+f['m'])
                check(f['s'] in db.surfaces.values(), 'Nieznany typ podłoża.')
                target = mat if f['m'] == mat.lower() else f['m']
                values[target, f['s']].append((i, f, step))
        offset += len(ids)
        for (material, surface), items in values.items():
            corners = ids[[i for i, _, _ in items]]
            tri, uv = arrays[1][corners], arrays[12][corners]
            original = tri.copy()
            steps = np.array([s for _, _, s in items])
            for i, (_, f, _) in enumerate(items):
                if f:
                    tri[i] = np.reshape(f['p'], (3, 3))
                    uv[i] = np.reshape(f['uv'], (3, 2))
            for step in np.unique(steps):
                later = [b for i, b in brushes if i > step]
                if later:
                    mask = steps == step
                    pts = tri[mask].reshape(-1, 3)
                    tri[mask, :, 1] = heights(pts, later, original[mask, :, 1].ravel()).reshape(-1, 3)
            if material not in names:
                names.append(material)
            changed = np.any(original != tri, axis=(1, 2))
            groups.append((*build_part(header, names.index(material), arrays, corners, tri, uv, changed), surface))
    check(max(patches) < offset and 0 < len(groups) <= 2048, 'Nieaktualne indeksy siatki. Sprawdź źródła.')
    out = bytearray(raw[:103])
    struct.pack_into('<I', out, 99, len(groups))
    bounds = np.array([g[1] for g in groups])
    struct.pack_into('<6f', out, 49, *bounds.min(0)[:3], *bounds.max(0)[3:])
    for body, *_ in groups:
        out.extend(body)
    struct.pack_into('<I', out, 10, len(out))
    struct.pack_into('<I', out, 29, len(out)-33)
    visual = resource_table(out, names, tail)
    streams(visual)
    check(len(list(parts(visual))) == len(groups), 'Niepełny zapis modelu terenu.')
    return visual, build_physics(collision, groups, catalog.game/'NxCooking.dll')
