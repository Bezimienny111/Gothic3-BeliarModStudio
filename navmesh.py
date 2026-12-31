"""Editor NavMesh. Recast consumes the edited terrain and world-space obstacle triangles."""
import base64
from collections import OrderedDict
from pathlib import Path
import math
import os
import struct
import subprocess
import uuid

import numpy as np

from formats import check

BRIDGE = Path(__file__).with_name('build')/'navmesh.exe'


class NoPath(ValueError):
    """The mesh loaded but the requested crossing could not be calculated."""


def defaults():
    return dict(height=180, width=35, climb=40, slope=45, obstacles=True, strokes=[])


def number(value, lower, upper):
    return type(value) in (float, int) and lower <= value <= upper


def vector(values, size=3):
    return isinstance(values, list) and len(values) == size and all(number(v, -1000000, 1000000) for v in values)


def native_changes(plan):
    return bool(plan.get('native') and (plan.get('links') or plan['strokes']))


def validate(plan):
    check(isinstance(plan,dict) and type(plan.get('native',False)) is bool, 'Invalid native navigation option.')
    check(isinstance(plan, dict) and type(plan.get('obstacles')) is bool, 'Invalid NPC profile.')
    for field, a, b in [('height', 80, 320), ('width', 10, 120), ('climb', 5, 100), ('slope', 1, 89)]:
        check(number(plan.get(field), a, b), 'Invalid NPC parameter · '+field)
    masks = plan.get('strokes')
    links = plan.get('links',[])
    check(isinstance(links,list) and len(links)<=64,'XNAV · limit 64.')
    for pair in links:
        check(isinstance(pair,list) and len(pair)==2 and all(vector(p) for p in pair)
              and 100<=math.dist(*pair)<=10000,'XNAV · A–B 1–100 m.')
    check(isinstance(masks, list) and len(masks) <= 8192, 'NavMesh · limit 8192.')
    for stroke in masks:
        check(vector(stroke, 5) and 20 <= stroke[3] <= 3000 and stroke[4] in (-1, 0, 1),
              'Invalid NavMesh mask.')
    return plan


def run(payload, route=False, cache=False, *, segment=False, contours=False, any_angle=False, trace=False):
    check(BRIDGE.is_file(), 'NavMesh · python -B build_navmesh.py')
    try:
        args = ['cache'] if cache else (['path'] if route else [])
        if contours:
            args.append('contours')
        if trace:
            args.append('trace')
        elif any_angle:
            args.append('angle')
        elif segment:
            args.append('segment')
        proc = subprocess.run([str(BRIDGE)]+args, input=payload, capture_output=True,
                              timeout=30, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('NavMesh · timeout') from exc
    messages = {8: 'Brak dostępnej powierzchni. Zmniejsz promień NPC lub zmień obszar.',
                15: 'Punkt startowy jest poza NavMesh.', 16: 'Cel jest poza NavMesh.',
                17: 'Brak przejścia w tym obszarze.', 18: 'Invalid Adanos tile. Rebuild navmesh.exe.'}
    if proc.returncode in (15,16,17):
        if trace:
            raise NotImplementedError('NavMesh · python -B build_navmesh.py')
        raise NoPath(messages[proc.returncode])
    if contours and proc.returncode==13:
        raise ValueError('NavMesh · python -B build_navmesh.py')
    check(proc.returncode == 0, messages.get(proc.returncode, f'Recast / Detour · {proc.returncode}'))
    return proc.stdout


def trace_segments(mesh,tracks,*,cache=False):
    """Run both ray directions per adjacent pair, with no joins between tracks."""
    check(1<=len(tracks)<=2000,'Invalid Detour track count.')
    # Keep the existing path header so older bridges can safely reject the query.
    parts = [bytes(24),mesh,struct.pack('<i',len(tracks))]
    for points in tracks:
        xyz = np.asarray(points,dtype='<f4')
        check(2<=len(xyz)<=30001 and xyz.shape==(len(xyz),3) and np.isfinite(xyz).all(),
              'Invalid Detour trace coordinates.')
        parts.extend((struct.pack('<i',len(xyz)),xyz.tobytes()))
    raw = run(b''.join(parts),route=True,cache=cache,trace=True)
    if not raw.startswith(b'TRC1'):
        raise NotImplementedError('NavMesh · python -B build_navmesh.py')
    check(len(raw)==4+2*sum(len(p)-1 for p in tracks) and set(raw[4:]).issubset(b'CBP?MOS'),
          'Invalid Detour trace result.')
    offset = 4
    results = []
    for points in tracks:
        end = offset+2*(len(points)-1)
        results.append([raw[i:i+2].decode('ascii') for i in range(offset,end,2)])
        offset = end
    return results


def path_with_segment(payload,*,cache=False,any_angle=False):
    """Keep reading the path from older bridges without inferring direct reachability."""
    raw = run(payload,route=True,cache=cache,segment=True,any_angle=any_angle)
    if any_angle and not raw.startswith(b'ANG1'):
        raise NotImplementedError('NavMesh · python -B build_navmesh.py')
    if not any_angle and len(raw)%12==0:
        return raw,None
    check(len(raw)%12==8 and raw.startswith(b'ANG1' if any_angle else b'RAY1'),'Invalid Detour segment result.')
    count, = struct.unpack_from('<i',raw,4)
    return raw[8:],dict(clear=count>0,polygons=abs(count)) if count else None


def obstacles(lib, models, x, z, radius, missing):
    check(isinstance(models, list) and len(models) <= 40000, 'Too many models.')
    cache = {}
    total = 0
    for model, pose in models:
        check(vector(pose, 16) and isinstance(model, str), 'Invalid obstacle.')
        if model in missing:
            continue
        if model not in cache:
            geometry = lib.get(model)
            if not geometry:
                missing.add(model)
                continue
            vertices, indices = map(base64.b64decode, geometry)
            cache[model] = (np.frombuffer(vertices, '<f4').reshape(-1, 3),
                            np.frombuffer(indices, '<u4').reshape(-1, 3))
        pts, idx = cache[model]
        transform = np.asarray(pose, dtype='<f4').reshape(4, 4)
        vertices = pts @ transform[:3, :3]+transform[3, :3]
        lo, hi = vertices.min(0), vertices.max(0)
        if hi[0] < x-radius or lo[0] > x+radius or hi[2] < z-radius or lo[2] > z+radius:
            continue
        total += len(idx)
        check(total < 2900000 and np.abs(vertices).max() < 2000000, 'NavMesh · wybierz mniejszy obszar.')
        yield vertices[idx].tobytes()


def read_contours(raw):
    """Split the optional contour diagnostic from the normal Detour result."""
    check(raw.startswith(b'CTR1'),'Rebuild navmesh.exe for contour diagnostics.')
    dtype = np.dtype([('points','<f4',(2,3)),('region','<i4'),('neighbor','<i4')])
    offset = 4
    result = {}
    for stage in ('raw','simplified'):
        check(offset+4<=len(raw),'Missing Recast contour count.')
        count, = struct.unpack_from('<I',raw,offset)
        offset += 4
        end = offset+count*dtype.itemsize
        check(end+8<=len(raw),'Truncated Recast contours.')
        edges = np.frombuffer(raw,dtype,count,offset)
        check(np.isfinite(edges['points']).all(),'Invalid Recast contour coordinates.')
        result[stage] = edges
        offset = end
    return result,raw[offset:]


def build(catalog, center, radius, plan, floor, models, trunks, comparison=False,*,contours=None):
    validate(plan)
    check(vector(center, 2) and radius in (3000, 6000, 10000), 'Invalid NavMesh tile.')
    x, z = center
    ground = base64.b64decode(floor, validate=True)
    check(0 < len(ground) <= 36000000 and not len(ground)%36 and np.abs(np.frombuffer(ground, '<f4')).max() < 1000000,
          'Invalid terrain geometry.')
    solids = bytearray()
    missing = set()
    if plan['obstacles']:
        for block in obstacles(catalog.meshes, models, x, z, radius, missing):
            solids.extend(block)
        check(isinstance(trunks, list) and len(trunks) < 40000, 'Invalid tree list.')
        for trunk in trunks:
            check(vector(trunk, 4) and 0 < trunk[3] <= 300, 'Invalid trunk.')
            a, b, c, r = trunk
            pts = [(a+dx*r, b+dy, c+dz*r) for dy in (-60, 350) for dx, dz in ((1,1),(1,-1),(-1,-1),(-1,1))]
            for i in range(4):
                j = (i+1)%4
                for index in (i, j, j+4, i, j+4, i+4):
                    solids.extend(struct.pack('<3f', *pts[index]))
    masks = [s for s in plan['strokes'] if abs(s[0]-x) <= radius+s[3] and abs(s[2]-z) <= radius+s[3]]
    header = struct.pack('<7f3i', x, z, radius, plan['height'], plan['width'], plan['climb'], plan['slope'],
                         len(ground)//36, len(solids)//36, len(masks))
    payload = header+ground+solids+np.asarray(masks, dtype='<f4').tobytes()
    if contours is not None:
        edges,raw = read_contours(run(payload,contours=True))
        contours.update(edges)
    else:
        raw = run(payload)
    size, = struct.unpack_from('<I', raw)
    count, = struct.unpack_from('<I', raw, size+4)
    detail = raw[size+8:]
    check(count > 0 and len(detail) and len(detail)%36 == 0, 'Invalid Recast mesh.')
    if comparison:
        return np.frombuffer(detail,'<f4').reshape(-1,3,3),missing
    if not hasattr(catalog, 'nav_tiles'):
        catalog.nav_tiles = OrderedDict()
    token = uuid.uuid4().hex
    catalog.nav_tiles[token] = raw[:size+4]
    while len(catalog.nav_tiles) > 8:
        catalog.nav_tiles.popitem(last=False)
    return dict(token=token, polys=count, detail=base64.b64encode(detail).decode(),
                obstacles=len(solids)//36, missingModels=sorted(missing), center=center, radius=radius)


def route(catalog, token, start, end):
    check(token in getattr(catalog, 'nav_tiles', {}), 'Odśwież NavMesh.')
    check(vector(start) and vector(end), 'Invalid path endpoints.')
    raw,segment = path_with_segment(struct.pack('<6f', *start, *end)+catalog.nav_tiles[token])
    points = np.frombuffer(raw, '<f4').reshape(-1, 3).tolist()
    check(len(points) >= 2 and all(vector(p) for p in points), 'Invalid path result.')
    return dict(points=points, segment=segment, length=sum(math.dist(a, b) for a, b in zip(points, points[1:])))
