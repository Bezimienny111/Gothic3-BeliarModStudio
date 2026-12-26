"""Native G3 movement zones and connecting paths in world centimetres."""
from collections import defaultdict
from heapq import heappop, heappush
from math import dist, isfinite
import re
import struct

from formats import check, genome, u32


def nav_entities(raw):
    end, names, _ = genome(raw)
    if 'Point' not in names or 'bTValArray<class bCVector>' not in names:
        return
    point_tag = struct.pack('<HHH', names.index('Point'), names.index('bTValArray<class bCVector>'), 30)
    for hit in re.compile(re.escape(point_tag)).finditer(raw, 0, end):
        p = hit.start()
        start = p-325
        if start < 0 or raw[start:start+4] != b'\x53\x00\x01\x00':
            continue
        idx, = struct.unpack_from('<H', raw, p-19)
        if idx >= len(names) or names[idx] not in ('gCNavZone_PS', 'gCNavPath_PS'):
            continue
        count = u32(raw, p+11)
        check(count <= 16384 and u32(raw, p+6) == 5+12*count and p+15+12*count <= end,
              'Uszkodzona geometria nawigacji')
        if count < (3 if names[idx] == 'gCNavZone_PS' else 2):
            continue
        mat = struct.unpack_from('<16f', raw, start+43)
        points = []
        for x, y, z in struct.iter_unpack('<3f', raw[p+15:p+15+12*count]):
            v = [mat[12+j]+x*mat[j]+y*mat[j+4]+z*mat[j+8] for j in range(3)]
            check(all(isfinite(a) and abs(a) < 1000000 for a in v), 'Błędna pozycja strefy')
            points.append(tuple(round(a) for a in v))
        guid = raw[start+4:start+20]
        links = []
        if names[idx] == 'gCNavPath_PS':
            pos = p+15+12*count
            for tag in ('ZoneAEntityID', 'ZoneBEntityID'):
                header = struct.pack('<HHHI', names.index(tag), names.index('bCPropertyID'), 30, 20)
                field = raw.find(header, pos, min(end, pos+128+count*4))
                check(field != -1, 'Nie znaleziono końca ścieżki')
                links.append(raw[field+10:field+26])
        yield guid, points, links


def portals(raw):
    """Read the counted section of world-space path endpoints in NavigationMap.xnav v3."""
    check(raw[14:29] == b'GE3-NAV-MAP\x03\0\0\0', 'Nieobsługiwana wersja NavigationMap')
    zone = rb'(?:\x01\x00\x01\x00\x00\x01\x00\x01(.{16})\x00{4}|\x01\x00\x00\x01\x00\x00)'
    path = rb'\x01\x00\x01\x01\x00\x01\x00\x01(.{16})\x00{4}'
    link = re.compile(rb'(.{12})'+zone+path, re.S)
    for hit in re.finditer(rb'\x01\x00\x01\x01\x00\x01\x00\x01', raw):
        start = hit.start()-40
        if start < 5 or raw[start-5] != 1:
            continue
        count = u32(raw, start-4)
        if not (0 < count <= 100000 and count % 2 == 0):
            continue
        pos = start
        result = defaultdict(list)
        for _ in range(count):
            row = link.match(raw, pos)
            if not row:
                break
            point = struct.unpack('<3f', row[1])
            if not all(abs(v) < 1000000 for v in point):
                break
            result[row[3]].append((row[2], tuple(map(round, point))))
            pos = row.end()
        else:
            pairs = {k: v for k, v in result.items() if len(v) == 2}
            if len(pairs) >= count * 0.45:
                return pairs
    raise ValueError('Nie rozpoznano połączeń w NavigationMap.xnav')


def contains(points, x, z):
    inside = False
    ax, _, az = points[-1]
    for bx, _, bz in points:
        if (az > z) != (bz > z) and x < ax+(bx-ax)*(z-az)/(bz-az):
            inside = not inside
        ax, az = bx, bz
    return inside


def length(line):
    return sum(map(dist, line, line[1:]))


def inside_route(polygon, start, end):
    """Return intermediate vertices of a visible path inside one zone."""
    import shapely
    from shapely.ops import nearest_points

    shape = shapely.Polygon([(x, z) for x, _, z in polygon])
    check(shape.is_valid, 'Niepoprawny wielokąt strefy na trasie.')
    # Portal coordinates are rounded to centimetres, sometimes just outside the boundary.
    area = shape.buffer(1.5, join_style='mitre')
    shapely.prepare(area)

    def project(p):
        x, y, z = p
        point = shapely.Point(x, z)
        if area.covers(point):
            return p
        border, _ = nearest_points(shape, point)
        return (round(border.x), y, round(border.y))

    first, last = project(start), project(end)
    if first == last:
        return [] if start == first == end else [first]
    points = [first, last, *polygon]
    flat = [(x, z) for x, _, z in points]
    queue = [(dist(first, last), 0, 0)]
    costs = {0: 0}
    previous = {}
    while queue:
        _, cost, i = heappop(queue)
        if cost > costs[i]:
            continue
        if i == 1:
            path = []
            while i:
                path.append(points[i])
                i = previous[i]
            path.append(first)
            return [p for p in reversed(path) if p != start and p != end]
        candidates = [j for j in range(1, len(points))
                      if cost+dist(points[i], points[j]) < costs.get(j, float('inf'))]
        if not candidates:
            continue
        lines = shapely.linestrings([[flat[i], flat[j]] for j in candidates])
        for j, visible in zip(candidates, shapely.covers(area, lines)):
            if visible:
                previous[j] = i
                costs[j] = cost+dist(points[i], points[j])
                heappush(queue, (costs[j]+dist(points[j], last), costs[j], j))
    raise ValueError('Nie znaleziono przejścia wewnątrz strefy.')


class Network:
    def __init__(self):
        self.zones = {}
        self.paths = {}
        self.places = {}
        self.neighbors = defaultdict(list)
        self.portals = {}

    def add(self, raw, filename):
        local = []
        for guid, points, links in nav_entities(raw):
            if links:
                self.paths[guid] = (points, links)
            else:
                self.zones[guid] = points
                local.extend(points)
        match = re.fullmatch(r'G3_(?:Myrtana|Nordmar|Nordmr|Varant)_01_(.+?)_NavZones?_01_SHyb\.node',
                             filename, re.I)
        if match and local and not match[1].lower().startswith(('outdoor', 'landscape')):
            name = match[1].replace('_', ' ')
            self.places[name] = [round(sum(axis)/len(axis)) for axis in zip(*local)]

    def connect(self):
        self.neighbors.clear()
        for guid, (points, (a, b)) in self.paths.items():
            if guid in self.portals:
                (a, first), (b, last) = self.portals[guid]
                points = [first, *points[1:-1], last]
            if a in self.zones and b in self.zones and a != b:
                self.neighbors[a].append((b, points))
                self.neighbors[b].append((a, points[::-1]))

    def nearest(self, position):
        x, y, z = position
        best = (float('inf'), None, None)
        for key, polygon in self.zones.items():
            inside = contains(polygon, x, z)
            a = polygon[-1]
            for b in polygon:
                dx, dz = b[0]-a[0], b[2]-a[2]
                t = max(0, min(1, ((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz or 1)))
                px, pz = a[0]+t*dx, a[2]+t*dz
                py = a[1]+t*(b[1]-a[1])
                score = (py-y)**2 + (0 if inside else (px-x)**2+(pz-z)**2)
                if score < best[0]:
                    best = score, key, position if inside else (round(px), round(py), round(pz))
                a = b
        return best[1:]

    def route(self, start, end):
        for point in (start, end):
            check(len(point) == 3 and all(isfinite(v) and abs(v) < 1000000 for v in point),
                  'Niepoprawne współrzędne trasy')
        a, origin = self.nearest(tuple(start))
        b, target = self.nearest(tuple(end))
        check(a and b, 'Brak stref nawigacji w danych.')
        check(max(dist(start, origin), dist(end, target)) <= 10000,
              'Punkt leży ponad 100 m od strefy ruchu. Wybierz bliższe miejsce.')
        # Select the sequence of portals by a straight-line estimate, then fit each turn.
        first = (a, origin)
        costs = {first: 0}
        queue = [(dist(origin, target), 0, first)]
        parents = {}
        while queue:
            _, cost, state = heappop(queue)
            if cost > costs[state]:
                continue
            zone, point = state
            if zone == b:
                steps = []
                while state != first:
                    state, line = parents[state]
                    steps.append((state[0], line))
                core = [origin]
                for key, line in reversed(steps):
                    core.extend(inside_route(self.zones[key], core[-1], line[0]))
                    core.extend(line)
                core.extend(inside_route(self.zones[b], core[-1], target))
                core.append(target)
                return dict(points=core, crossings=len(steps), distance=round(length(core)/100, 1),
                            gaps=[round(dist(start, origin)/100, 1), round(dist(end, target)/100, 1)])
            for neighbor, line in self.neighbors[zone]:
                nxt = neighbor, line[-1]
                updated = cost+dist(point, line[0])+length(line)
                if updated < costs.get(nxt, float('inf')):
                    costs[nxt] = updated
                    parents[nxt] = state, line
                    heappush(queue, (updated+dist(line[-1], target), updated, nxt))
        raise ValueError('Brak ciągłego połączenia stref. Sprawdź oba punkty i warstwy nawigacji.')
