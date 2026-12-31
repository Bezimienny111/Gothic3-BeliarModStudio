"""Native G3 movement zones and connecting paths in world centimetres."""
from collections import defaultdict
from copy import copy
from functools import cache
from heapq import heappop, heappush
from math import cos, dist, isfinite, pi
import re
import struct
import uuid

from formats import check, genome, u32


def nav_entities(raw, radii=None):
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
            if radii is not None:
                # Preserve the axis even if a mod uses an unfamiliar width property.
                radii.pop(guid,None)
                if 'Radius' in names and 'bTValArray<float>' in names:
                    tag = struct.pack('<HHHIBI',names.index('Radius'),names.index('bTValArray<float>'),
                                      30,5+count*4,1,count)
                    if raw.startswith(tag,pos) and pos+15+count*4<=end:
                        values = struct.unpack_from(f'<{count}f',raw,pos+15)
                        if all(0<r<1000000 for r in values):
                            radii[guid] = values
            for tag in ('ZoneAEntityID', 'ZoneBEntityID'):
                header = struct.pack('<HHHI', names.index(tag), names.index('bCPropertyID'), 30, 20)
                field = raw.find(header, pos, min(end, pos+128+count*4))
                check(field != -1, 'Nie znaleziono końca ścieżki')
                links.append(raw[field+10:field+26])
        yield guid, points, links


def exclusion_sections(raw):
    """Read the counted NegZone section after the XNAV v3 spatial grid."""
    check(raw[14:29]==b'GE3-NAV-MAP\x03\0\0\0','Nieobsługiwana wersja NavigationMap')
    end = u32(raw,10)
    check(33<end<=len(raw),'XNAV · nieprawidłowy rozmiar danych.')
    pos = 33
    def count():
        nonlocal pos
        check(pos+5<=end and raw[pos]==1,'XNAV · nieprawidłowa tabela blokad.')
        pos += 5
        return u32(raw,pos-4)

    for _ in range(count()):
        for _ in range(count()):
            for _ in range(count()):
                # Grid entries reference either a zone or a path.
                check(raw[pos:pos+8] in (b'\1\0\1\0\0\1\0\1',b'\1\0\1\1\0\1\0\1'),
                      'XNAV · nieznany wpis siatki stref.')
                pos += 28
    pos += 24  # world bounds and X/Z cell sizes
    zones = {}
    for _ in range(count()):
        size = count()
        check(size<=16384 and pos+12*size+57<=end,'XNAV · nieprawidłowy rozmiar blokady.')
        points = list(struct.iter_unpack('<3f',raw[pos:pos+12*size]))
        pos += 12*size
        ccw,parent,key = struct.unpack_from('<B20s20s',raw,pos+16)
        pos += 57
        check(ccw<=1 and parent[16:]==key[16:]==bytes(4) and key[:16] not in zones
              and all(abs(v)<1000000 for point in points for v in point),
              'XNAV · nieprawidłowe dane blokady.')
        zones[key[:16]] = (parent[:16],points)
    return zones,pos


def negative_zones(raw):
    return exclusion_sections(raw)[0]


def circle_records(raw,pos):
    """Read the XNAV v3 NegCircle table, retaining its exact byte range for export checks."""
    end = u32(raw,10)
    start = pos
    def count():
        nonlocal pos
        check(pos+5<=end and raw[pos]==1,'XNAV · nieprawidłowa tabela NegCircle.')
        pos += 5
        return u32(raw,pos-4)

    records = {}
    for _ in range(count()):
        size = count()
        check(size in (1,2) and pos+16*size+38<=end,'XNAV · nieprawidłowy rozmiar NegCircle.')
        points = list(struct.iter_unpack('<3f',raw[pos:pos+12*size]))
        pos += 12*size
        check(count()==size,'XNAV · liczba promieni nie pasuje do liczby środków.')
        radii = struct.unpack_from('<%df'%size,raw,pos)
        pos += 4*size
        flags = u32(raw,pos)
        pos += 4
        parents = count()
        check(pos+20*parents+24<=end,'XNAV · niepełny wpis NegCircle.')
        ids = raw[pos:pos+20*(parents+1)]
        pos += len(ids)
        height, = struct.unpack_from('<f',raw,pos)
        pos += 4
        key = ids[-20:-4]
        check(key not in records and all(ids[i+16:i+20]==bytes(4) for i in range(0,len(ids),20))
              and all(abs(v)<1000000 for p in points for v in p) and abs(height)<1000000
              and all(abs(r)<1000000 for r in radii),'XNAV · nieprawidłowe dane NegCircle.')
        areas = tuple(ids[i:i+16] for i in range(0,20*parents,20))
        records[key] = (areas,points,radii,flags,height)
    return records,raw[start:pos]


def circle_outline(points,radii,height,clearance=0):
    """Circumscribe each disk, joining paired disks conservatively by their convex hull."""
    import shapely
    disks = [shapely.Point(x,z).buffer((r+clearance)/cos(pi/16),quad_segs=4)
             for (x,_,z),r in zip(points,radii)]
    hull = shapely.GeometryCollection(disks).convex_hull
    return [(x,height,z) for x,z in list(hull.exterior.coords)[:-1]]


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


def guid(key):
    return key.hex().upper()+'00000000'


def inside_route(polygon, start, end, component=None):
    """Return intermediate vertices of a visible path inside one zone."""
    import shapely
    from shapely.ops import nearest_points

    shape = component if component is not None else shapely.Polygon([(x, z) for x, _, z in polygon])
    check(shape.is_valid, 'Niepoprawny wielokąt strefy na trasie.')
    # Portal coordinates are rounded to centimetres, sometimes just outside the boundary.
    area = shape.buffer(1.5 if component is None else 1e-6, join_style='mitre')
    shapely.prepare(area)

    def project(p):
        x, y, z = p
        point = shapely.Point(x, z)
        if area.covers(point):
            return p
        border, _ = nearest_points(shape, point)
        if component is not None:
            return (border.x,y,border.y)
        return (round(border.x), y, round(border.y))

    first, last = project(start), project(end)
    if first == last:
        return [] if start == first == end else [first]
    if component is None:
        return visible_turns(area,polygon,first,last,start,end)
    # Some outdoor zones have hundreds of holes. Add only holes hit by a proposed path.
    rings = [shape.exterior]
    remaining = list(shape.interiors)
    while True:
        vertices = [(x,y,z) for ring in rings for x,z,y in list(ring.coords)[:-1]]
        walk = shapely.Polygon(rings[0],rings[1:]).buffer(1e-6,join_style='mitre')
        shapely.prepare(walk)
        via = visible_turns(walk,vertices,first,last,start,end)
        line = shapely.LineString([(x,z) for x,_,z in (first,*via,last)])
        if area.covers(line):
            return via
        hit = shapely.intersects(line,remaining)
        check(hit.any(),'Nie znaleziono przejścia wewnątrz strefy.')
        rings.extend(r for r,used in zip(remaining,hit) if used)
        remaining = [r for r,used in zip(remaining,hit) if not used]


def path_detour(line,radii,obstacles,height):
    """Keep the original bends. Clip each obstacle to the part of the slope it can obstruct."""
    import shapely
    walk = [line[0]]
    hits = {}
    for i,(a,b) in enumerate(zip(line,line[1:])):
        axis = shapely.LineString([a[::2],b[::2]])
        dy = b[1]-a[1]
        if not axis.length:
            for key,(polygon,bounds) in obstacles.items():
                if bounds and (bounds[1]+1<min(a[1],b[1]) or bounds[0]-1>max(a[1],b[1])+height):
                    continue
                if polygon.covers(shapely.Point(a[::2])):
                    return None,{key:list(a)}
            walk.append(b)
            continue
        dx,dz = (b[0]-a[0])/axis.length,(b[2]-a[2])/axis.length

        def edge(t,side):
            r = side*(radii[i]*(1-t)+radii[i+1]*t) if radii else 0
            return (a[0]+t*(b[0]-a[0])-dz*r,a[2]+t*(b[2]-a[2])+dx*r,a[1]+t*dy)

        def strip(left,right):
            return shapely.Polygon([edge(left,1),edge(right,1),edge(right,-1),edge(left,-1)])

        blocks = []
        contacts = []
        for key,(polygon,bounds) in obstacles.items():
            left,right = 0,1
            if bounds:
                low,high = bounds[0]-height-1,bounds[1]+1
                if max(a[1],b[1])<low or min(a[1],b[1])>high:
                    continue
                if dy:
                    t,u = sorted(((low-a[1])/dy,(high-a[1])/dy))
                    left,right = max(0,t),min(1,u)
                    if right<=left:
                        continue
            if radii and (left or right<1):
                polygon = polygon.intersection(strip(left,right))
            if polygon.is_empty:
                continue
            blocks.append(polygon)
            crossing = axis.intersection(polygon)
            if not crossing.is_empty:
                t = min(axis.project(shapely.Point(p),normalized=True) for p in shapely.get_coordinates(crossing))
                x,z,y = edge(t,0)
                contacts.append((t,key,[round(v,1) for v in (x,y,z)]))
        if not contacts:
            walk.append(b)
            continue
        leg_hits = {key:point for _,key,point in sorted(contacts)}
        if not radii:
            return None,leg_hits
        free = strip(0,1).difference(shapely.union_all(blocks))
        ends = shapely.MultiPoint([a[::2],b[::2]])
        part = next((p for p in shapely.get_parts(free) if p.area and p.covers(ends)),None)
        if part is None:
            return None,leg_hits
        for key,point in leg_hits.items():
            hits.setdefault(key,point)
        for x,_,z in inside_route(None,a,b,part):
            t = axis.project(shapely.Point(x,z),normalized=True)
            walk.append((x,a[1]+t*dy,z))
        walk.append(b)
    return walk,hits


def visible_turns(area,vertices,first,last,start,end):
    import shapely
    if area.covers(shapely.LineString([first[::2],last[::2]])):
        return [p for p in (first,last) if p!=start and p!=end]
    points = [first, last, *vertices]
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
    def __init__(self,world=None):
        self.world = world
        self.changed_heights = {}
        self.zones = {}
        self.paths = {}
        self.path_radii = {}
        self.places = {}
        self.neighbors = defaultdict(list)
        self.portals = {}
        self.blocks = {}
        self.circle_offset = None
        self._circles = None
        self._circle_index = None
        self.exclusions = defaultdict(list)
        self._areas = {}
        self.map_file = None
        self.layers = {}
        self.owners = {}
        self.bounds = {}

    def load_map(self,filename,raw):
        links = portals(raw)
        self.blocks,self.circle_offset = exclusion_sections(raw)
        self._circles = None
        self._circle_index = None
        self.portals = links
        self.map_file = filename,raw

    def add(self, raw, filename):
        local = []
        for guid, points, links in nav_entities(raw,self.path_radii):
            self.owners[guid] = filename
            if links:
                self.paths[guid] = (points, links)
            else:
                self.zones[guid] = points
                local.extend(points)
        match = re.fullmatch(r'G3_(?:Myrtana|Nordmar|Nordmr|Varant)_01_(.+?)_NavZones?_01_SHyb\.node',
                             filename.split('/')[-1], re.I)
        if match and local and not match[1].lower().startswith(('outdoor', 'landscape')):
            name = match[1].replace('_', ' ')
            self.places[name] = [round(sum(axis)/len(axis)) for axis in zip(*local)]

    def path_geometry(self, guid):
        points, (a, b) = self.paths[guid]
        if guid in self.portals:
            (a, first), (b, last) = self.portals[guid]
            points = [first, *points[1:-1], last]
        return points, (a, b)

    def connect(self):
        self._circle_index = None
        self.neighbors.clear()
        self._areas.clear()
        self.exclusions.clear()
        for zone,points in self.blocks.values():
            if zone in self.zones and len(points)>=3:
                self.exclusions[zone].append(points)
        self.bounds = {k:tuple((min(axis),max(axis)) for axis in zip(*polygon))
                       for k,polygon in self.zones.items()}
        for guid in self.paths:
            points, (a, b) = self.path_geometry(guid)
            if a in self.zones and b in self.zones and a != b:
                self.neighbors[a].append((b, points, guid))
                self.neighbors[b].append((a, points[::-1], guid))

    def nearest(self, position):
        x, y, z = position
        best = (float('inf'), None, None)
        for key, polygon in self.zones.items():
            # A zone cannot be closer than its enclosing box, even on a different floor.
            bounds = self.bounds.get(key)
            if bounds and sum(max(lo-v,0,v-hi)**2 for v,(lo,hi) in zip(position,bounds))>=best[0]:
                continue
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

    def areas(self,zone):
        import shapely
        if zone not in self._areas:
            def shape(points):
                # GEOS interpolates the third ordinate at clipped boundary vertices.
                poly = shapely.Polygon([(x,z,y) for x,y,z in points])
                check(poly.is_valid,'Niepoprawny wielokąt strefy na trasie.')
                return poly
            outer = shape(self.zones[zone])
            holes = shapely.union_all([shape(p) for p in self.exclusions[zone]])
            free = outer.difference(holes)
            self._areas[zone] = outer,[p for p in shapely.get_parts(free) if p.area>0]
        return self._areas[zone]

    def component(self,zone,point):
        if zone not in self.exclusions:
            return 0
        import shapely
        outer,parts = self.areas(zone)
        pos = shapely.Point(point[0],point[2])
        gap = outer.distance(pos)+1e-6
        for i,area in enumerate(parts):
            if area.distance(pos)<=gap:
                return i
        return None

    def approach(self,zone,start,end):
        if zone not in self.exclusions:
            return inside_route(self.zones[zone],start,end)
        i = self.component(zone,start)
        check(i is not None and i==self.component(zone,end),'XNAV · blokada odcina przejście w strefie.')
        return inside_route(self.zones[zone],start,end,self.areas(zone)[1][i])

    def circle_data(self):
        if self._circles is None:
            check(self.circle_offset is not None,'XNAV · brak danych NegCircle.')
            self._circles = circle_records(self.map_file[1],self.circle_offset)
        return self._circles

    def object_heights(self,key,object_y):
        if key in self.changed_heights:
            return self.changed_heights[key]
        if self.world is None:
            return None
        uid = str(uuid.UUID(bytes_le=key))
        obj = self.world.objects.get(uid)
        if not obj or obj[1]<0:
            return None
        path,index = obj[:2]
        layer = self.world.layers[path]
        # World-space AABB of this object, excluding its descendants.
        pos = layer.offsets[index]
        y, = struct.unpack_from('<f',layer.raw,pos+52)
        lo,hi = struct.unpack_from('<f8xf',layer.raw,pos+180)
        if abs(y-object_y)<.5 and -1000000<lo<hi<1000000:
            return lo,hi

    def avoid_path(self,key,obstacles,height,clearance=0):
        """Replace both directions in the trial graph, or search for another crossing."""
        import shapely
        line,(a,b) = self.path_geometry(key)
        records,_ = self.circle_data()
        outlines,shapes = {},{}
        for k in obstacles:
            _,points,radii,_,object_y = records[k]
            outlines[k] = circle_outline(points,radii,object_y,clearance)
            shapes[k] = shapely.Polygon([p[::2] for p in outlines[k]]),self.object_heights(k,object_y)
        alternative,hits = path_detour(line,self.path_radii.get(key),shapes,height)
        if not hits:
            return None
        for zone,walk in ((a,alternative),(b,alternative and alternative[::-1])):
            self.neighbors[zone] = [(other,walk if path==key else points,path)
                                    for other,points,path in self.neighbors[zone] if path!=key or walk]
        return dict(path=guid(key),xyz=next(iter(hits.values())),detour=bool(alternative),
                    unknownHeight=sum(shapes[k][1] is None for k in hits),
                    unknownWidth=key not in self.path_radii,
                    obstacles=[guid(k) for k in hits]),{k:outlines[k] for k in hits}

    def circle_index(self):
        if self._circle_index is not None:
            return self._circle_index
        records,_ = self.circle_data()
        by_zone = defaultdict(list)
        by_path = defaultdict(list)
        skipped = 0
        for key,(parents,_,radii,flags,_) in records.items():
            zones = [k for k in parents if k in self.zones]
            paths = [k for k in parents if k in self.paths]
            if not (zones or paths) or flags or min(radii)<=0:
                skipped += 1
                continue
            for path in paths:
                by_path[path].append(key)
            for zone in zones:
                by_zone[zone].append(key)
        self._circle_index = by_zone,by_path,skipped
        return self._circle_index

    def route(self,start,end,circles=False,npc_height=180,clearance=0):
        check(type(clearance) in (float,int) and 0<=clearance<=120 and (circles or clearance==0),
              'NegCircle · wymagany odstęp 0–120 cm przy włączonym omijaniu przeszkód.')
        if not circles:
            return self._route(start,end)
        import shapely
        records,_ = self.circle_data()
        by_zone,by_path,skipped = self.circle_index()

        # Keep the catalog untouched. Add only obstacles encountered on a proposed walk.
        trial = copy(self)
        trial.neighbors = self.neighbors.copy()
        trial.exclusions = defaultdict(list,{k:v.copy() for k,v in self.exclusions.items()})
        trial._areas = {}
        used = {}
        def include(key,polygon):
            if key not in used:
                used[key] = polygon
                for parent in records[key][0]:
                    if parent in self.zones:
                        trial.exclusions[parent].append(polygon)
                        trial._areas.pop(parent,None)

        checked = set()
        crossings = []
        for _ in range(16):
            segments = []
            route = trial._route(start,end,segments,crossings,used)
            previous = len(used),len(crossings)
            for zone,line in segments:
                if zone in self.paths:
                    if zone in checked or zone not in by_path:
                        continue
                    checked.add(zone)
                    result = trial.avoid_path(zone,by_path[zone],npc_height,clearance)
                    if result:
                        row,hits = result
                        crossings.append(row)
                        for k,polygon in hits.items():
                            include(k,polygon)
                    continue
                walk = shapely.LineString([p[::2] for p in line])
                x0,z0,x1,z1 = walk.bounds
                for key in by_zone.get(zone,()):
                    if key in used:
                        continue
                    _,points,radii,_,height = records[key]
                    margin = (max(radii)+clearance)/cos(pi/16)
                    xs,_,zs = zip(*points)
                    if max(xs)+margin<x0 or max(zs)+margin<z0 or min(xs)-margin>x1 or min(zs)-margin>z1:
                        continue
                    polygon = circle_outline(points,radii,height,clearance)
                    if not walk.intersects(shapely.Polygon([p[::2] for p in polygon])):
                        continue
                    include(key,polygon)
            if previous==(len(used),len(crossings)):
                return dict(route,circleExclusions=list(used.values()),circleTotal=len(records),
                            circleSkipped=skipped,pathObstacles=crossings,clearanceCm=clearance)
        raise ValueError('XNAV · nie udało się ominąć grupy przeszkód NegCircle. Skróć trasę.')

    def _route(self,start,end,segments=None,crossings=(),circles=None):
        for point in (start, end):
            check(len(point) == 3 and all(isfinite(v) and abs(v) < 1000000 for v in point),
                  'Niepoprawne współrzędne trasy')
        a, origin = self.nearest(tuple(start))
        b, target = self.nearest(tuple(end))
        check(a and b, 'Brak stref nawigacji w danych.')
        blocked,details = [],[]
        component = cache(self.component)
        def endpoint(key,p,label):
            if component(key,p) is not None:
                return p
            import shapely
            from shapely.ops import nearest_points
            _,areas = self.areas(key)
            if not areas:
                xyz = ' / '.join(str(round(v,1)) for v in p)
                raise ValueError(f'XNAV · {label} · XYZ {xyz} cm · blokada obejmuje całą strefę. · '
                                 'Przenieś punkt poza przeszkodę lub zmień położenie obiektu.')
            pos = shapely.Point(p[0],p[2])
            edge,_ = nearest_points(min(areas,key=lambda area:area.distance(pos)),pos)
            blocked.append(label)
            # Only include outlines actually applied to this zone. Another floor may share XZ.
            covering = {id(poly) for poly in self.exclusions[key]
                        if shapely.Polygon([v[::2] for v in poly]).contains(pos)}
            details.append(dict(endpoint=label,zone=guid(key),xyz=list(p),
                                projected=[round(edge.x,3),p[1],round(edge.y,3)],shiftXZCm=round(pos.distance(edge),3),
                                negZones=[guid(k) for k,(parent,poly) in self.blocks.items()
                                          if parent==key and id(poly) in covering],
                                negCircles=[guid(k) for k,poly in (circles or {}).items() if id(poly) in covering]))
            return (edge.x,p[1],edge.y)
        origin = endpoint(a,origin,'A')
        target = endpoint(b,target,'B')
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
            part = component(zone,point)
            if part is None:
                continue
            if zone == b and part==component(b,target):
                steps = []
                while state != first:
                    state, line, path = parents[state]
                    steps.append((state[0], line, path))
                steps.reverse()
                core = [origin]
                for key, line, path in steps:
                    via = self.approach(key,core[-1],line[0])
                    if segments is not None:
                        segments.append((key,[core[-1],*via,line[0]]))
                        segments.append((path,line))
                    core.extend(via)
                    core.extend(line)
                via = self.approach(b,core[-1],target)
                if segments is not None:
                    segments.append((b,[core[-1],*via,target]))
                core.extend(via)
                core.append(target)
                return dict(points=core, crossings=len(steps), distance=round(length(core)/100, 1),
                            blockedEnds=blocked,blockedDetails=details,pathIds=[guid(path) for _,_,path in steps],
                            zoneIds=[guid(zone) for zone,_,_ in steps]+[guid(b)],
                            gaps=[round(dist(start, origin)/100, 3), round(dist(end, target)/100, 3)])
            for neighbor, line, path in self.neighbors[zone]:
                if part!=component(zone,line[0]):
                    continue
                nxt = neighbor, line[-1]
                updated = cost+dist(point, line[0])+length(line)
                if updated < costs.get(nxt, float('inf')):
                    costs[nxt] = updated
                    parents[nxt] = state, line, path
                    heappush(queue, (updated+dist(line[-1], target), updated, nxt))
        closed = next((r for r in crossings if not r['detour']),None)
        if closed:
            details = ''
            if closed['unknownHeight']:
                details += ' · Brak wysokości obiektu. Sprawdź poziom przejścia w 3D.'
            if closed['unknownWidth']:
                details += ' · Brak promienia ścieżki. Sprawdź warstwę .node.'
            raise ValueError('XNAV · nie znaleziono obejścia na ścieżce. Sprawdź szerokość i wysokość przeszkody. · XYZ '+
                             ' / '.join(map(str,closed['xyz']))+' cm'+details+' · '+closed['path'])
        raise ValueError('Brak ciągłego połączenia stref. Sprawdź oba punkty i warstwy nawigacji.')
