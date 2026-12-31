"""Validate exported terrain and preserve existing vertex lighting across UV edits."""
from collections import defaultdict
from pathlib import Path
import struct
import zlib

import numpy as np

from formats import check, genome, u32
from landscape import parts
from meshes import MeshLibrary, streams
from sculpt import affected_cells


def object_tiles(raw,pos,end,blocks=None,spans=None):
    """Return BGRA views backed by the supplied buffer. Terrain writers still reject tiled maps."""
    count, = struct.unpack_from('<H',raw,pos)
    pos += 2
    for i in range(count):
        magic,version,index,_,_,w,h,size = struct.unpack_from('<IH6I',raw,pos)
        check(magic==0x11223344 and version==1 and index==i and size in (0,w*h*4)
              and pos+30+size<=end,'XLMP · invalid object tile.')
        pos += 30
        start = pos-4
        if blocks is not None:
            pixels = np.frombuffer(raw,'u1',size,pos).reshape(h,w,4) if size else None
            blocks.append((w,h,pixels))
        pos += size
        if size:
            check(pos+4+4*h<=end and u32(raw,pos)==4*h,'XLMP · invalid object tile rows.')
            pos += 4+4*h
        if spans is not None:
            spans.append((start,pos))
    return pos,count


def lightmap_groups(raw, cell, *, object_counts=None, object_maps=None, object_spans=None):
    end, names, _ = genome(raw)
    check(u32(raw, 29)==end-33, 'XLMP · nieznany rozmiar danych.')
    check(names and names[0] == 'eCResourceLightmap_PS' and Path(names[-1]).name.lower() == cell,
          'XLMP · niezgodny model.')
    groups = []
    pos = 79
    for _ in range(u32(raw, 75)):
        check(raw[pos:pos+4] == b'\1\3\0\1', 'XLMP · nieznany nagłówek grupy.')
        count = u32(raw, pos+4)
        colors = pos+8
        pos += 8 + count*4
        check(pos+5 <= end and raw[pos] == 1 and u32(raw, pos+1) == count,
              'XLMP · niezgodne strumienie.')
        directions = pos+5
        pos = directions + count*12
        if object_counts is None and object_maps is None and object_spans is None:
            check(raw[pos:pos+2] == b'\0\0', 'XLMP · nieznany koniec grupy.')
            pos += 2
        else:
            blocks = [] if object_maps is not None else None
            spans = [] if object_spans is not None else None
            pos,tiles = object_tiles(raw,pos,end,blocks,spans)
            if object_spans is not None:
                object_spans.append(spans)
            if object_counts is not None:
                object_counts.append(tiles)
            if object_maps is not None:
                object_maps.append(blocks)
        groups.append((np.frombuffer(raw, 'V4', count, colors), np.frombuffer(raw, 'V12', count, directions)))
    check(pos+1 == end and raw[pos] == 0, 'XLMP · nieznane zakończenie.')
    return groups


def vertex_keys(arrays):
    # Coincident vertices in Varant can carry distinct XLMP alpha values.
    fields = [arrays[1].view('<u4'),arrays[3].view('<u4')]
    if 5 in arrays:
        fields.append(arrays[5]>>24)
    values = np.ascontiguousarray(np.column_stack(fields))
    return values.view('V'+str(values.itemsize*values.shape[1])).ravel()


def samples_by_vertex(source, groups):
    known = {}
    for vertices, (colors, directions) in zip(source, groups):
        for key, color, direction in zip(vertices, colors, directions):
            key = key.tobytes()
            sample = color.tobytes()+direction.tobytes()
            if known.setdefault(key, sample) != sample:
                known[key] = None
    return known


def correspondence(source, target, groups):
    """Assess index changes without assuming a nearby vertex has identical illumination."""
    known = samples_by_vertex(source, groups)
    same = moved = missing = ambiguous = 0
    for i, vertices in enumerate(target):
        for j, vertex in enumerate(vertices):
            key = vertex.tobytes()
            if i<len(source) and j<len(source[i]) and source[i][j].tobytes()==key:
                same += 1
            elif key not in known:
                missing += 1
            elif known[key] is None:
                ambiguous += 1
            else:
                moved += 1
    return dict(sameIndex=same, otherIndex=moved, missing=missing, ambiguous=ambiguous)


def triangles(arrays, keys):
    # Ignore material order, retain winding, normals and repeated triangles.
    corners = np.concatenate([k[a[0].ravel()] for a,k in zip(arrays, keys)])
    return np.sort(corners.view('V'+str(3*corners.itemsize)))


def pack_lightmap(raw, cell, groups):
    """Rebuild the colour and direction streams of a parsed terrain XLMP."""
    end = u32(raw, 10)
    check(u32(raw, 29)==end-33, 'XLMP · nieznany rozmiar danych.')
    out = bytearray(raw[:75])+struct.pack('<I', len(groups))
    for colors, vectors in groups:
        check(colors.nbytes==4*len(colors) and vectors.nbytes==12*len(colors),
              'XLMP · niezgodne strumienie.')
        count = struct.pack('<I', len(colors))
        out.extend(b'\1\3\0\1'+count+colors.tobytes())
        out.extend(b'\1'+count+vectors.tobytes()+b'\0\0')
    out.append(0)
    struct.pack_into('<I', out, 10, len(out))
    struct.pack_into('<I', out, 29, len(out)-33)
    out.extend(raw[end:])
    result = bytes(out)
    lightmap_groups(result, cell)
    return result


def remap_lightmap(raw, cell, source, target):
    """Only copy original samples for an exact match of the entire cell's geometry."""
    groups = lightmap_groups(raw, cell)
    old = [a for _,_,a in parts(source)]
    new = [a for _,_,a in parts(target)]
    if len(old)!=len(groups) or any(5 not in a for a in old+new):
        return
    for a,(colors,_) in zip(old, groups):
        if len(a[1])!=len(colors) or not np.array_equal(a[5].ravel()>>24, colors.view('<u4')>>24):
            return
    before, after = [vertex_keys(a) for a in old], [vertex_keys(a) for a in new]
    if not np.array_equal(triangles(old,before), triangles(new,after)):
        return
    samples = samples_by_vertex(before, groups)
    packed = []
    for a,keys in zip(new, after):
        rows = [samples.get(k.tobytes()) for k in keys]
        if None in rows:
            return
        data = np.frombuffer(b''.join(rows), 'u1').reshape(-1,16)
        if not np.array_equal(a[5].ravel()>>24, data[:,3]):
            return
        packed.append((data[:,:4],data[:,4:]))
    return pack_lightmap(raw, cell, packed)


FAILURES = (ValueError, IndexError, OSError, struct.error, zlib.error)


def lighting_sources(catalog):
    maps = MeshLibrary(catalog, 'Lightmaps')
    sources = defaultdict(list)
    for name in maps.files:
        if name.endswith('.xlmp'):
            sources[name.rsplit('_{', 1)[0]+'.xcmsh'].append(name)
    return maps, sources


def edited_lightmaps(catalog, actions, models=None):
    cells = {a['cell'] for a in actions if a['mode']=='mesh'}
    if not cells:
        return {}
    try:
        maps, sources = lighting_sources(catalog)
    except FAILURES:
        return {}
    files = {}
    for cell in sorted(cells):
        if len(sources[cell])!=1:
            continue
        name = sources[cell][0]
        try:
            raw = maps.read(name)
            if models is None:
                files[maps.resource_path(name)] = raw
            else:
                target = models[catalog.meshes.resource_path(cell)]
                result = remap_lightmap(raw, cell, catalog.meshes.read(cell), target)
                if result and result!=raw:
                    files[maps.resource_path(name)] = result
        except FAILURES:
            # The preflight report identifies unsupported or stale lightmaps.
            continue
    return files


def edge_keys(models):
    # Weld coincident corners across materials and cells at millimetre precision.
    edges = []
    for raw in models:
        vertices, ids = streams(raw)
        xyz = np.rint(vertices.reshape(-1, 3).astype(float)*10).astype(np.int32)
        triangles = xyz[ids].reshape(-1, 3, 3)
        edges.append(triangles[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2, 3))
    pairs = np.concatenate(edges)
    keys = pairs.view('V12').reshape(-1, 2)
    keys.sort(axis=1)
    return keys.view('V24').ravel()


def boundary(keys):
    _, first, counts = np.unique(keys, return_index=True, return_counts=True)
    return first[counts == 1]


def inspect(catalog, models, actions, lightmaps=None):
    """Report changed open edges and stale lighting. Never rewrite a game's XLMP."""
    edited = {a['cell'] for a in actions if a['mode'] == 'mesh'}
    warnings = ['Studio nie przelicza zapisanego oświetlenia. Sprawdź cienie po zmianie terenu.']
    # Include neighbouring cells inside the brush footprint even when absent from the package.
    original = {name:catalog.meshes.read(name) for name, _ in affected_cells(catalog.meshes, actions)}
    before = edge_keys(original.values())
    after = edge_keys((original | models).values())
    # Height brushes preserve face order. Follow each existing boundary edge as it moves.
    prior = before if edited or len(before)!=len(after) else after
    added = {e.tobytes() for e in after[boundary(after)]} - {e.tobytes() for e in prior[boundary(before)]}
    examples = [[v/10 for v in struct.unpack('<6i', edge)] for edge in sorted(added)[:10]]
    if added:
        warnings.append('Nowe otwarte krawędzie. Sprawdź szczeliny przy współrzędnych XYZ · '
                        + str(len(added)) + ' · ' + str(examples[0][:3]))
    sources = defaultdict(list)
    try:
        maps, sources = lighting_sources(catalog)
    except FAILURES:
        warnings.append('XLMP · błąd odczytu archiwum oświetlenia.')
    lighting = []
    for cell, raw in models.items():
        row = dict(cell=cell, files=sources[cell], vertices=[len(a[1]) for _, _, a in parts(raw)])
        lighting.append(row)
        if len(row['files']) != 1:
            row['status'] = 'unresolved'
            warnings.append('XLMP · brak jednoznacznego pliku oświetlenia · '+cell)
            continue
        try:
            name = row['files'][0]
            groups = lightmap_groups(maps.read(name), cell)
            row['lightVertices'] = [len(colors) for colors,_ in groups]
        except FAILURES:
            row['status'] = 'unreadable'
            warnings.append('XLMP · nieznany format lub niezgodny model · '+cell)
            continue
        source = [vertex_keys(a) for _,_,a in parts(original[cell])]
        if row['lightVertices'] != list(map(len, source)):
            row['status'] = 'sourceMismatch'
            warnings.append('XLMP · niezgodność z modelem źródłowym · '+cell)
            continue
        target = [vertex_keys(a) for _,_,a in parts(raw)]
        row['mapping'] = correspondence(source, target, groups)
        if lightmaps and name in lightmaps:
            packed = lightmap_groups(lightmaps[name], cell)
            row['packedVertices'] = [len(c) for c,_ in packed]
            check(row['packedVertices']==row['vertices'], 'XLMP · niezgodność z eksportowaną siatką.')
            row['status'] = 'remapped'
        elif row['lightVertices'] != row['vertices']:
            row['status'] = 'mismatch'
            warnings.append('XLMP · różne liczby wierzchołków. Sprawdź podział siatki i materiały · '+cell)
        elif cell in edited:
            row['status'] = 'checkOrder'
            warnings.append('XLMP · sprawdź kolejność wierzchołków po przebudowie · '+cell)
        else:
            row['status'] = 'countsOnly'
    return dict(newOpenEdges=len(added), examplesCm=examples, lighting=lighting), warnings
