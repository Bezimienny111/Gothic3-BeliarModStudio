"""Rebuild affected Gothic 3 paths and native exclusion polygons from edited geometry."""
import base64
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import uuid

import numpy as np
import shapely

from formats import check
from meshes import describe
from navigation import Network, circle_records, exclusion_sections, guid, inside_route, length, nav_entities, portals
from worldedit import matrix, transform, transformed_bounds
import navmesh

HOME = Path(__file__).resolve().parent
STEP = 8000
RADIUS = 6000


def tools():
    java = Path(os.environ.get('JAVA_HOME',''))/'bin/jjs.exe'
    candidates = [java,*sorted(Path('C:/Program Files/Java').glob('*/bin/jjs.exe'),reverse=True)]
    jjs = os.environ.get('BELIAR_JJS') or shutil.which('jjs') or next((p for p in candidates if p.is_file()),'')
    jar = os.environ.get('BELIAR_G3DIT') or next((p for p in (HOME/'g3dit.jar',HOME.parent/'g3dit/g3dit.jar',
                  Path('V:/G3 Modding/g3dit.jar')) if p.is_file()),'')
    return dict(jjs=str(jjs),g3dit=str(jar),node=shutil.which('node') or '',recast=str(navmesh.BRIDGE))


def moved_circles(s):
    """Apply the same world delta as DynamicLayer.apply, including attached objects."""
    if not s.moves or not s.nav_plan['obstacles']:
        return []
    records,_ = s.catalog.navigation.circle_data()
    changes = {}
    world = s.catalog.world
    for path,group in world.grouped().items():
        layer = world.layers[path]
        for root,uid,move in group:
            if root<0:  # brush instances have no per-object GUID
                continue
            origin = matrix(layer.raw,layer.offsets[root])
            pose,delta = transform(origin,move)
            pending = [root]
            while pending:
                index = pending.pop()
                if not move.get('copyOf'):
                    pending.extend(layer.children.get(index,()))
                at = layer.offsets[index]
                source = layer.raw[at-39:at-23]
                if source not in records:
                    continue
                target = uuid.UUID(uid).bytes_le if index==root else source
                check(target not in changes and (target==source or target not in records),
                      'XNAV · kolizja identyfikatora NegCircle · '+uid)
                _,points,radii,kind,y = records[source]
                center = matrix(layer.raw,at)[3,:3]
                check(abs(center[1]-y)<.5 and min(radii)>0 and kind==0,
                      'XNAV · sprawdź wysokość, typ i promień źródłowej przeszkody NegCircle · '+uid)
                moved = (np.array([*points,center])-origin[3,:3]) @ delta + pose[3,:3]
                changes[target] = dict(id=guid(target),source=guid(source),points=moved[:-1].tolist(),
                                       radii=[r*move['scale'] for r in radii],xyz=moved[-1].tolist())
    return list(changes.values())


def nearby_circles(net,additions,changes,adjustments=()):
    """Use XZ bounds for new areas and paths whose elevation changed."""
    adjustments = list(adjustments)
    if not additions and not adjustments:
        return []
    moved = {bytes.fromhex(row['id'][:32]) for row in changes}
    keys,boxes = [],[]
    for key,(_,points,radii,flags,_) in net.circle_data()[0].items():
        if key in moved or flags or min(radii)<=0:
            continue
        x,_,z = zip(*points)
        r = max(radii)
        keys.append(key)
        boxes.append((min(x)-r,min(z)-r,max(x)+r,max(z)+r))
    if not keys:
        return []
    left,bottom,right,top = np.asarray(boxes).T
    targets = {}
    def collect(uid,points,width,field):
        x,_,z = zip(*points)
        pad = width+1  # portal rounding in centimetres
        near = (left<=max(x)+pad)&(bottom<=max(z)+pad)&(right>=min(x)-pad)&(top>=min(z)-pad)
        for i in np.flatnonzero(near):
            item = targets.setdefault(keys[i],dict(id=guid(keys[i]),targets=[]))
            item.setdefault(field,[]).append(uid)
    for row in additions:
        collect(row['id'],row['points'],row.get('width',0),'targets')
    for row in adjustments:
        key = bytes.fromhex(row['id'][:32])
        check(key in net.path_radii,'XNAV · brak promieni zmienionej ścieżki · '+row['id'])
        collect(row['id'],net.paths[key][0],max(net.path_radii[key]),'adjust')
    return list(targets.values())


def verify_circles(net,raw,offset,changes,heights=None):
    records,original = net.circle_data()
    if not changes:
        check(raw.startswith(original,offset),'XNAV · nieoczekiwana zmiana tabeli NegCircle.')
        return []
    actual,_ = circle_records(raw,offset)
    edited = {bytes.fromhex(row['id'][:32]):row for row in changes}
    check(actual.keys()==records.keys()|edited.keys() and
          all(k in edited or actual[k]==v for k,v in records.items()),
          'XNAV · nieoczekiwana zmiana innych wpisów NegCircle.')
    report = []
    modified = False
    for key,row in edited.items():
        parents,points,radii,kind,y = actual[key]
        if 'targets' in row:
            previous = records[key]
            old = list(map(guid,previous[0]))
            areas = list(map(guid,parents))
            preserved,removed,required = [],[],[]
            if row.get('adjust'):
                check(heights and row['id'] in heights,'XNAV · brak porównania wysokości · '+row['id'])
                before,after = heights[row['id']]
                for path in row['adjust']:
                    if (path in old)!=(path in before):
                        preserved.append(path)
                    elif path in old and path not in after:
                        removed.append(path)
                    elif path not in old and path in after:
                        required.append(path)
            kept = [p for p in old if p not in removed]
            added = areas[len(kept):]
            check(actual[key][1:]==previous[1:] and areas[:len(kept)]==kept and
                  len(added)==len(set(added)) and set(required)<=set(added)<=set(row['targets']+required) and
                  not set(added).intersection(old),
                  'XNAV · niezgodne przypisania istniejącej przeszkody · '+row['id'])
            modified |= bool(added or removed)
            if added or removed or preserved:
                report.append(dict(uid=str(uuid.UUID(bytes_le=key)),copy=False,addedAreas=added,
                                   removedAreas=removed,preservedAreas=preserved,
                                   xyz=[points[0][0],y,points[0][2]],areas=areas))
            continue
        modified = True
        check(len(points)==len(row['points']) and kind==0 and abs(y-row['xyz'][1])<.1
              and all(math.dist(a,b)<.1 for a,b in zip(points,row['points']))
              and all(abs(a-b)<.01 for a,b in zip(radii,row['radii'])),
              'XNAV · niezgodna geometria NegCircle · '+row['id'])
        report.append(dict(uid=str(uuid.UUID(bytes_le=key)),copy=row['id']!=row['source'],xyz=row['xyz'],
                           areas=[guid(parent) for parent in parents]))
    if not modified:
        check(raw.startswith(original,offset),'XNAV · nieoczekiwana zmiana tabeli NegCircle.')
    return report


def encode_map(net,blocks,edits,circles,obstacles=True):
    paths = sorted(edits)
    name,raw = net.map_file
    additions = [r for rows in edits.values() for r in rows if 'kind' in r]
    if obstacles:
        adjustments = [r for rows in edits.values() for r in rows if 'dy' in r]
        circles = circles+nearby_circles(net,additions,circles,adjustments)
    new_links = {bytes.fromhex(r['id'][:32]):r['links'] for r in additions if r['kind']=='link'}
    anchors = {key for pair in new_links.values() for key in pair}
    references = sorted(set(net.owners.values()).difference(paths)) if circles else []
    indices = {path:i for i,path in enumerate(paths+references)}
    owners = {guid(k):indices[path] for k,path in net.owners.items()} if circles else {}
    if circles:
        owners.update({row['id']:indices[path] for path in paths for row in edits[path] if 'kind' in row})
    request = dict(blocks=blocks,circles=circles,owners=owners,references=len(references),layers=[edits[k] for k in paths],
                   anchors={guid(k):q for k,q in net.zones.items() if guid(k) in anchors})
    parts = [json.dumps(request).encode(),raw,*(net.layers[k] for k in paths+references)]
    payload = b''.join(struct.pack('>I',len(b))+b for b in parts)
    config = tools()
    check(Path(config['jjs']).is_file() and Path(config['g3dit']).is_file(),
          'XNAV · Ustaw BELIAR_JJS (Java 8 jjs.exe) i BELIAR_G3DIT (g3dit.jar).')
    cmd = [config['jjs'],'-J-Xmx1300m','-cp',config['g3dit'],str(HOME/'native_nav.js')]
    proc = subprocess.run(cmd,input=payload,capture_output=True,timeout=180,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    check(proc.returncode==0,'XNAV · '+proc.stderr.decode('utf-8','replace')[-1000:])
    result = {}
    pos = 0
    for target in [name,*paths,'heights']:
        size, = struct.unpack_from('>I',proc.stdout,pos)
        pos += 4
        result[target] = proc.stdout[pos:pos+size]
        check(size and len(result[target])==size,'Incomplete navigation layer.')
        pos += size
    check(pos==len(proc.stdout),'Unexpected navigation output.')
    after = portals(result[name])
    parsed,offset = exclusion_sections(result[name])
    circle_report = verify_circles(net,result[name],offset,circles,json.loads(result.pop('heights')))
    check(len(parsed)==len(net.blocks)+len(blocks) and all(parsed.get(k)==v for k,v in net.blocks.items()),
          'XNAV · nieoczekiwana zmiana istniejących blokad.')
    for block in blocks:
        key = bytes.fromhex(block['id'][:32])
        parent,points = parsed.get(key,(b'',[]))
        check(guid(parent)==block['parent'] and len(points)==len(block['points'])
              and all(math.dist(a,b)<0.1 for a,b in zip(points,block['points'])),
              'XNAV · niezgodna geometria nowej blokady.')
    check(after.keys()==net.portals.keys()|new_links.keys(),'XNAV · changed path IDs.')
    zones = dict(request['anchors'])
    zones.update({r['id']:r['points'] for r in additions if r['kind']=='zone'})
    for key,links in new_links.items():
        check([guid(k) if k else None for k,p in after[key]]==links,'XNAV · invalid new portals.')
        for side,zone,(_,point) in zip('AB',links,after[key]):
            boundary = shapely.Polygon([(x,z) for x,y,z in zones[zone]]).boundary
            delta = boundary.distance(shapely.Point(point[0],point[2]))
            check(delta<=5,f'XNAV · {side} · XYZ {point} cm · {delta:.2f} cm > 5 cm · '
                  'wejście poza granicą strefy. Przesuń A lub B bliżej krawędzi.')
    for key,pair in net.portals.items():
        check([p[0] for p in after[key]]==[p[0] for p in pair],'XNAV · changed zone links.')
    for path in paths:
        old_radii,new_radii = {},{}
        before = {k:(q,b) for k,q,b in nav_entities(net.layers[path],old_radii)}
        updated = {k:(q,b) for k,q,b in nav_entities(result[path],new_radii)}
        added = {bytes.fromhex(r['id'][:32]) for r in edits[path] if 'kind' in r}
        check(not added & before.keys() and before.keys()|added==updated.keys(),'Changed navigation layer entities.')
        changed = {row['id']:row for row in edits[path]}
        for k,(points,links) in updated.items():
            entry = changed.get(guid(k))
            if k in added:
                if links:
                    check(k in new_radii and all(abs(r-entry['width'])<.001 for r in new_radii[k]),
                          'XNAV · niezgodny promień nowej ścieżki.')
                check([guid(link) for link in links]==entry.get('links',[]) and len(points)==len(entry['points'])
                      and all(math.dist(a,b)<2 for a,b in zip(points,entry['points'])),
                      'XNAV · invalid new entity.')
                continue
            check(new_radii.get(k)==old_radii.get(k),'XNAV · zmieniony promień istniejącej ścieżki.')
            old,old_links = before[k]
            if not entry:
                check(before[k]==updated[k],'Unexpected change in navigation layer.')
                continue
            check(links==old_links and len(points)==len(old) and
                  all(a[::2]==b[::2] and abs(a[1]-y)<=1 for a,b,y in zip(points,old,entry['y'])),
                  'XNAV · path validation failed.')
    return result,circle_report


def tiles(s):
    """Use disjoint cores and a 20 m overlap for the Recast boundary."""
    areas = defaultdict(list)
    def mark(p,r):
        x,y,z = p
        r += s.nav_plan['width']+80
        for i in range(math.floor((x-r)/STEP),math.floor((x+r)/STEP)+1):
            for j in range(math.floor((z-r)/STEP),math.floor((z+r)/STEP)+1):
                areas[i,j].append((x,y,z,r))
    for x,y,z,r,mode in s.nav_plan['strokes']:
        if mode<0:
            mark((x,y,z),r)
    for op in s.sculpt:
        if op['mode']=='mesh':
            from meshes import MeshLibrary
            if not hasattr(s.catalog,'meshes'):
                s.catalog.meshes = MeshLibrary(s.catalog)
            cell = s.catalog.meshes.cell(op['cell'])
            for index,faces in op['faces'].items():
                check(int(index)<len(cell),'Invalid terrain triangle.')
                for points in [cell[int(index)],*(np.reshape(f['p'],(3,3)) for f in faces)]:
                    center = points.mean(axis=0)
                    mark(center.tolist(),float(np.linalg.norm(points-center,axis=1).max()))
        elif op['mode']!='image':
            mark((op['x'],op['y'],op['z']),op['radius'])
    if s.nav_plan['obstacles']:
        for uid,move in s.moves.items():
            obj = describe(s.catalog.world,move.get('copyOf',uid))
            if obj['kind'] in ('item','npc','grass','bush','point'):
                continue
            bounds = obj['bounds'] or [-300]*3+[300]*3
            extent = math.hypot(*(max(abs(a),abs(b)) for a,b in zip(bounds,bounds[3:])))
            mark(move['xyz'],min(10000,extent*move.get('scale',1)))
    return areas


def surface_at(triangles,x,y,z,tolerance):
    """Nearest floor at the original height, keeping bridges and caves separate."""
    rel = triangles[:,:,[0,2]]-[x,z]
    mask = ((rel.min(axis=1)<=0)&(rel.max(axis=1)>=0)).all(axis=1)
    if not mask.any():
        return None
    a,b,c = rel[mask].transpose(1,0,2)
    cross = lambda p,q:p[:,0]*q[:,1]-p[:,1]*q[:,0]
    weights = np.stack([cross(b,c),cross(c,a),cross(a,b)],axis=1)
    total = weights.sum(axis=1)
    inside = (np.abs(total)>.001)&((weights>=-.001).all(axis=1)|(weights<=.001).all(axis=1))
    if not inside.any():
        return None
    heights = (weights[inside]*triangles[mask][inside,:,1]).sum(axis=1)/total[inside]
    best = float(heights[np.argmin(abs(heights-y))])
    return best if abs(best-y)<=tolerance else None


def geometry(s,center,compare=True,*,exclude_uid=None):
    from studio import query
    from cli import process_geometry
    region = query(s,'region',dict(x=center[0],z=center[1],radius=RADIUS))
    check(region['visual'],'XNAV · missing terrain.')
    region.pop('meshes')  # Recast resolves the requested obstacles in Python.
    payload = dict(region=region,center=center,radius=RADIUS,sculpt=s.sculpt,moves=s.moves,
                   plan=s.nav_plan,compare=compare)
    missing = set()
    if not compare:
        # Keep export queries out of the viewport's bounded Detour token cache.
        from types import SimpleNamespace
        context = SimpleNamespace(meshes=s.catalog.meshes,center=center)
        if exclude_uid:
            payload['excludeUid'] = exclude_uid
        contours = {}
        data = process_geometry(payload)
        mesh = navmesh.build(context,**data,contours=contours)
        if exclude_uid:
            context.terrain = np.frombuffer(base64.b64decode(data['floor']),'<f4').reshape(-1,3,3)
        raw = contours['raw']
        context.walls = raw['points'][raw['neighbor']==0]
        triangles = np.frombuffer(base64.b64decode(mesh['detail']),'<f4').reshape(-1,3,3)
        context.missing = set(mesh['missingModels'])
        return context,mesh['token'],triangles,context.missing
    before,after = process_geometry(payload)
    def build(data):
        floor = np.frombuffer(base64.b64decode(data['floor']),'<f4').reshape(-1,3,3)
        triangles,absent = navmesh.build(s.catalog,**data,comparison=True)
        missing.update(absent)
        return floor,triangles
    return build(before),build(after),missing


def footprint(mesh,area):
    polygons = shapely.polygons(mesh[:,:,[0,2]])
    selected = polygons[shapely.intersects(polygons,area)]
    return shapely.intersection(shapely.union_all(selected),area,grid_size=1)


def pieces(poly):
    if poly.geom_type=='Polygon':
        if poly.interiors:
            from shapely.ops import triangulate
            for triangle in triangulate(poly):
                yield from pieces(triangle.intersection(poly))
        elif poly.area>25:
            yield poly
    elif hasattr(poly,'geoms'):
        for part in poly.geoms:
            yield from pieces(part)


def zone_blocks(net,lost,floor,old,project):
    if lost.is_empty:
        return
    xmin,zmin,xmax,zmax = lost.bounds
    for key,points in net.zones.items():
        if not any(x>=xmin for x,y,z in points) or not any(x<=xmax for x,y,z in points):
            continue
        if not any(z>=zmin for x,y,z in points) or not any(z<=zmax for x,y,z in points):
            continue
        zone = shapely.Polygon([(x,z) for x,y,z in points])
        if not zone.is_valid:
            continue
        for poly in pieces(lost.intersection(zone)):
            p = poly.representative_point()
            nearest = min(points,key=lambda q:math.hypot(q[0]-p.x,q[2]-p.y))
            y = surface_at(floor,p.x,nearest[1],p.y,350)
            if y is None or surface_at(old,p.x,y,p.y,65) is None:
                continue
            coords = [[round(x,2),round(y,2),round(z,2)] for x,z in list(poly.exterior.coords)[:-1]]
            if len(coords)<3:
                continue
            identity = uuid.uuid5(uuid.NAMESPACE_URL,project+guid(key)+str(coords))
            yield dict(id=guid(identity.bytes_le),parent=guid(key),points=coords)


def nearby_zones(zones,point,margin=0):
    x,y,z = point
    for key,points in zones.items():
        if not (min(p[0] for p in points)-margin<=x<=max(p[0] for p in points)+margin and
                min(p[2] for p in points)-margin<=z<=max(p[2] for p in points)+margin):
            continue
        # Interpolate elevation along the nearest edge, not a remote vertex of a large zone.
        def distance(pair):
            a,b = pair
            dx,dz = b[0]-a[0],b[2]-a[2]
            t = min(1,max(0,((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz or 1)))
            return math.hypot(a[0]+t*dx-x,a[2]+t*dz-z),abs(a[1]+t*(b[1]-a[1])-y)
        _,delta = min(map(distance,zip(points,points[1:]+points[:1])))
        if delta<=200:
            shape = shapely.Polygon([(a,c) for a,b,c in points])
            if shape.is_valid:
                yield key,shape


def anchor(zones,point,width):
    pos = shapely.Point(point[0],point[2])
    found = [(key,shape) for key,shape in nearby_zones(zones,point) if shape.covers(pos)]
    check(len(found)<=1,'XNAV · strefy nakładają się. Przesuń punkt.')
    if found:
        key,shape = found[0]
        check(shape.boundary.distance(pos)>width,'XNAV · przesuń punkt głębiej do wnętrza strefy.')
        return key


def landing_area(mesh,target):
    x,y,z = target
    pos = shapely.Point(x,z)
    local = mesh[np.max(np.abs(mesh[:,:,1]-y),axis=1)<180]
    window = pos.buffer(420)
    parts = shapely.get_parts(footprint(local,window))
    walk = next((p for p in parts if p.area and p.contains(pos)),None)
    return local,pos,window,walk


def landing_clearance(mesh,target,points):
    """Measure the reloaded zone, including its interior, on the same floor as the generator."""
    _,_,window,walk = landing_area(mesh,target)
    zone = shapely.Polygon([(x,z) for x,_,z in points])
    if walk is None or not walk.covers(zone):
        outside = zone if walk is None else zone.difference(walk)
        p = outside.representative_point()
        return dict(covered=False,marginCm=0,zoneXZ=[round(p.x,2),round(p.y,2)])
    line = shapely.shortest_line(zone,walk.boundary)
    a,b = line.coords[0],line.coords[-1]
    # The 1 cm footprint grid can place the clipped boundary just inside the window.
    bounded = window.boundary.distance(shapely.Point(b))<=1
    result = dict(covered=True,marginCm=round(line.length,2),lowerBound=bounded,
                  zoneXZ=[round(v,2) for v in a])
    if not bounded:
        result['edgeXZ'] = [round(v,2) for v in b]
    return result


def landing_walls(edges,target):
    """Keep local outer edges and holes. Internal region boundaries are walkable."""
    x,y,z = target
    floor = edges[np.abs(edges[:,:,1]-y).max(1)<180]
    if not len(floor):
        return None
    # A boundary further than the closest endpoint plus the maximum zone radius
    # cannot be the closest one to the polygon. Raw segments span one 20 cm cell.
    distance = np.hypot(floor[:,:,0]-x,floor[:,:,2]-z).min(1)
    nearby = floor[distance<=distance.min()+420]
    return shapely.multilinestrings(nearby[:,:,[0,2]])


def safe_radius(pos,radius,minimum,walls):
    """Check both the generated octagon and the centimetre-rounded XNAV readback."""
    def fits(r):
        area = pos.buffer(r,quad_segs=2)
        coords = np.array([(round(x,2),round(z,2)) for x,z in area.exterior.coords],dtype='<f4')
        return shapely.Polygon(coords).distance(walls)>=10 and shapely.Polygon(np.rint(coords)).distance(walls)>=10
    if fits(radius):
        return radius
    # The unrounded inscribed octagon may fit where the bounding circle would not.
    check(fits(minimum),'XNAV · mniej niż 10 cm do krawędzi przed lub po uproszczeniu Recast. '
                        'Przesuń B w głąb dostępnego terenu.')
    lo,hi = minimum,radius
    while hi-lo>.01:
        mid = (lo+hi)/2
        if fits(mid):
            lo = mid
        else:
            hi = mid
    return lo


def landing(zones,mesh,target,width,walls=None,report=None):
    # Keep the new landing on one floor and inside Recast's eroded walkable area.
    local,pos,_,walk = landing_area(mesh,target)
    y = target[1]
    radius = min(400,walk.boundary.distance(pos)-10) if walk is not None else 0
    for _,zone in nearby_zones(zones,target,420):
        radius = min(radius,zone.distance(pos)-10)
    minimum = 2*width+20
    check(radius>=minimum,'XNAV · brak miejsca na strefę. Przesuń B na otwarty teren. '
          f'Promień dostępny / wymagany · {max(0,radius):.2f} / {minimum} cm')
    boundary = walk.boundary if walls is None else shapely.GeometryCollection([walk.boundary,walls])
    initial = radius
    radius = safe_radius(pos,radius,minimum,boundary)
    if report is not None:
        report.update(initialRadiusCm=round(initial,2),radiusCm=round(radius,2))
    points = []
    for a,c in list(pos.buffer(radius,quad_segs=2).exterior.coords)[:-1]:
        h = surface_at(local,a,y,c,150)
        check(h is not None,'XNAV · nierówny teren. Przesuń B na bardziej płaski grunt.')
        points.append([round(a,2),round(h,2),round(c,2)])
    return points


def portal_start(a,b,area,width):
    """Keep enough path inside the zone while limiting g3dit's slope-dependent offset."""
    segment = shapely.LineString([a[::2],b[::2]])
    cross = segment.intersection(area.boundary)
    if not segment.length or cross.geom_type!='Point' or cross.is_empty:
        return a
    depth = segment.project(cross)
    # g3dit advances by the horizontal distance along the 3D unit direction.
    # Reserve 1 cm of the 5 cm read-back tolerance for coordinate rounding.
    loss = 1-segment.length/math.dist(a,b)
    if depth*loss<=4:
        return a
    shift = depth-min(width+10,4/loss)
    center = segment.interpolate(shift)
    if area.boundary.distance(center)<width:
        # A short, steep segment may still fit the entire transverse width.
        dx,dz = (b[0]-a[0])/segment.length,(b[2]-a[2])/segment.length
        span = shapely.LineString([(center.x-dz*r,center.y+dx*r) for r in (-width,width)])
        if not area.contains(span) or area.boundary.distance(span)<1:
            return a
    return [x+(y-x)*shift/segment.length for x,y in zip(a,b)]


def trim_path(points,start,end,width):
    # G3 calculates each portal on the first or last segment only.
    for zone in (start,end):
        area = shapely.Polygon([(x,z) for x,y,z in zone])
        line = shapely.LineString([(x,z) for x,y,z in points])
        check(area.contains(shapely.Point(line.coords[0])) and not area.covers(shapely.Point(line.coords[-1]))
              and line.intersection(area.boundary).geom_type=='Point',
              'XNAV · trasa wielokrotnie przecina granicę strefy. Podziel ją na krótsze połączenia.')
        first = next(i for i,p in enumerate(points) if not area.covers(shapely.Point(p[0],p[2])))
        points = points[first-1:]
        points[0] = portal_start(points[0],points[1],area,width)
        points.reverse()
    return points


def approach_offset(zone, route, portal,turns=None):
    """Horizontal difference between the Recast approach and the XNAV zone preview."""
    from shapely.ops import substring
    start = route[0]
    reference = shapely.LineString([(x,z) for x,y,z in route])
    end = reference.project(shapely.Point(portal[0],portal[2]))
    approach = [start,*(inside_route(zone,start,portal) if turns is None else turns),portal]
    preview = shapely.LineString([(x,z) for x,y,z in approach])
    return round(preview.hausdorff_distance(substring(reference,0,end)),1)


def exported_network(net,output):
    """Re-read changed resources over the full active network without changing the catalog."""
    if not output:
        return net
    result = Network(net.world)
    result.zones = net.zones.copy()
    result.paths = net.paths.copy()
    result.path_radii = net.path_radii.copy()
    index = net.map_file[0]
    result.load_map(index,output[index])
    if net.world and net.world.moves:
        # A moved object may have rotated or scaled even if its origin stayed at the same height.
        original = net.circle_data()[0]
        current = result.circle_data()[0]
        result.changed_heights = {k:None for k,v in current.items() if k not in original or original[k][1:]!=v[1:]}
        for uid,move in net.world.moves.items():
            source = net.world.objects[move.get('copyOf',uid)]
            if source[1]<0:
                continue
            key = uuid.UUID(uid).bytes_le
            if key not in result.changed_heights:
                continue
            layer = net.world.layers[source[0]]
            pos = layer.offsets[source[1]]
            pose,_ = transform(matrix(layer.raw,pos),move)
            lo,hi = transformed_bounds(layer.raw,pos,pose)[:,1]
            if -1000000<lo<hi<1000000 and abs(pose[3,1]-current[key][4])<.5:
                result.changed_heights[key] = float(lo),float(hi)
    for path,raw in output.items():
        if path!=index:
            result.add(raw,path)
    result.connect()
    return result


def first_off_mesh(mesh,points,climb,*,details=None):
    """Sample the rounded XNAV centre line, including approaches inside zones."""
    lo,hi = mesh.min(1),mesh.max(1)
    margin = np.array([1.5,max(10,climb),1.5])
    for a,b in zip(points,points[1:]):
        mask = ((lo<=np.maximum(a,b)+margin)&(hi>=np.minimum(a,b)-margin)).all(1)
        local = mesh[mask]
        steps = max(1,math.ceil(math.dist(a,b)/5))
        for x,y,z in np.linspace(a,b,steps+1):
            # XNAV portals round to centimetres. Allow a small lateral rounding error.
            if not any(surface_at(local,x+dx,y,z+dz,margin[1]) is not None
                       for dx,dz in ((0,0),(1.5,0),(-1.5,0),(0,1.5),(0,-1.5))):
                if details is not None:
                    level = surface_at(mesh,x,y,z,math.inf)
                    if level is None:
                        details.update(reason='outsideXZ')
                    else:
                        details.update(reason='height',surfaceYcm=round(level,2),
                                       deltaYcm=round(float(y)-level,2),limitCm=float(margin[1]))
                return [round(float(v),1) for v in (x,y,z)]


def link_approach(net,index,side,zone,start,end):
    """Keep the failing link and its actual portal coordinates in export errors."""
    try:
        return net.approach(zone,start,end)
    except ValueError as exc:
        def xyz(point):
            return ' / '.join(str(round(v,1)) for v in point)
        details = [f'A–B #{index}',side,str(exc),f'NavZone {guid(zone)}',
                   f'XYZ {xyz(start)} → {xyz(end)} cm']
        if zone in net.exclusions:
            for key,(parent,points) in net.blocks.items():
                if parent!=zone or len(points)<3:
                    continue
                area = shapely.Polygon([p[::2] for p in points])
                if area.is_valid and any(area.contains(shapely.Point(p[::2])) for p in (start,end)):
                    details.append(f'NegZone {guid(key)}')
            details.append('Sprawdź blokady w strefie. Przesuń koniec ścieżki tak, aby dojście i wejście były po tej samej stronie blokady.')
        raise ValueError(' · '.join(details)) from exc


def check_approaches(net,created,plan):
    climb = plan['climb']
    for i,row in enumerate(created):
        route = row.pop('recastPoints')
        mesh = row['recastMesh']
        key = bytes.fromhex(row['id'][:32])
        if row.get('newZone'):
            destination = bytes.fromhex(row['links'][1][:32])
            points = net.zones[destination]
            row['landing'].update(landing_clearance(mesh,route[-1],points))
            walls = row.pop('landingWalls')
            if walls is not None:
                zone = shapely.Polygon([(x,z) for x,_,z in points])
                line = shapely.shortest_line(zone,walls)
                row['landing'].update(rawMarginCm=round(line.length,2),
                                      rawEdgeXZ=[round(v,2) for v in line.coords[-1]])
        offsets = {}
        outside,details = {},{}
        def inspect(section,points):
            info = {}
            point = first_off_mesh(mesh,points,climb,details=info)
            if point is not None:
                outside[section],details[section] = point,info
        for side,(zone,point) in zip('AB',net.portals[key]):
            polygon = net.zones[zone]
            approach = route if side=='A' else route[::-1]
            start = approach[0]
            turns = link_approach(net,i+1,side,zone,start,point)
            offsets[side] = approach_offset(polygon,approach,point,turns)
            inspect(side,[start,*turns,point])
        row['approachOffsetCm'] = offsets
        inspect('path',net.path_geometry(key)[0])
        if i and continues(created,plan['links'],i-1):
            previous = bytes.fromhex(created[i-1]['id'][:32])
            zone,enter = net.portals[previous][1]
            leave = net.portals[key][0][1]
            through = [enter,*link_approach(net,i+1,'Przejście między ścieżkami',zone,enter,leave),leave]
            inspect('junction',through)
        row['offMeshCm'] = outside
        if details:
            row['offMeshDetails'] = details


def preview_route(net,start,end,circles=False,height=180,clearance=0):
    try:
        route = net.route(start,end,circles,height,clearance)
    except ValueError as exc:
        return dict(error=str(exc))
    return dict(route,lengthM=round(length(route['points'])/100,3))


def compare_route(net,output,start,end,circles=False,height=180,clearance=0):
    check(navmesh.vector(start) and navmesh.vector(end),'Niepoprawne współrzędne trasy')
    updated = exported_network(net,output)
    added = [points for key,(parent,points) in updated.blocks.items()
             if key not in net.blocks and parent in updated.zones]
    before = preview_route(net,start,end,circles,height,clearance)
    return dict(before=before,after=before if updated is net else preview_route(updated,start,end,circles,height,clearance),
                addedExclusions=added)


def route_check(net,start,end,expected,circles=False,height=180,clearance=0,*,mesh=None,climb=40,on_mesh=None):
    """A graph preview can select a shorter pre-existing link instead of the planned chain."""
    def direction(key,a,b,ids):
        route = preview_route(net,a,b,circles,height,clearance)
        if 'error' in route:
            return route
        summary = dict(pathIds=route['pathIds'],zoneIds=route['zoneIds'],gaps=route['gaps'],blockedEnds=route['blockedEnds'],
                       lengthM=route['lengthM'],usesPlan=route['pathIds']==ids)
        if route.get('blockedDetails'):
            summary['blockedDetails'] = route['blockedDetails']
        if circles:
            summary.update(pathObstacles=route['pathObstacles'],circleCount=len(route['circleExclusions']))
        if clearance and follows_plan(summary):
            if mesh is None:
                summary['surface'] = dict(skipped='tiles')
            elif route['lengthM']>1000 or len(route['points'])>10000:
                summary['surface'] = dict(skipped='length')
            else:
                details = {}
                point = first_off_mesh(mesh,route['points'],climb,details=details)
                summary['surface'] = dict(offMeshCm=point,**details)
                if point is None and on_mesh is not None:
                    on_mesh[key] = route['points']
        return summary
    return dict(start=start,end=end,forward=direction('forward',start,end,expected),
                reverse=direction('reverse',end,start,expected[::-1]))


def continues(created,pairs,i):
    return (i+1<len(created) and created[i]['links'][1]==created[i+1]['links'][0]
            and pairs[i][1]==pairs[i+1][0])


def source_control(source,net,links,start,end,height):
    """Check if the old XNAV route already crosses newly planned checkpoints."""
    from npc_trace import chain_gates,projected_gates
    gates = chain_gates(links)
    def direction(a,b,ordered):
        route = preview_route(source,a,b,True,height)
        if 'error' in route:
            return route
        summary = {k:route[k] for k in ('lengthM','pathIds','gaps','blockedEnds')}
        if not any(route['gaps']) and not route['blockedEnds'] and route['lengthM']<=1000:
            hits = projected_gates(route['points'],net,ordered)
            summary.update(checkpoints=hits,allCheckpoints=len(hits)==len(ordered))
        return summary
    lengths = [length(net.path_geometry(bytes.fromhex(link['id'][:32]))[0]) for link in links]
    return dict(gates=len(gates),portalLengthsCm=[round(v,1) for v in lengths],
                forward=direction(start,end,gates),reverse=direction(end,start,gates[::-1]))


def recast_control(tiles,net,links,start,end,on_mesh=None,*,measure=None):
    """Predict the unrestricted route across the whole chain, without forcing via points."""
    from npc_trace import chain_gates,compare_projection,observation_point
    context,token = tiles[0]
    if any(other is not context or key!=token for other,key in tiles[1:]):
        return dict(skipped='tiles')
    gates = chain_gates(links)
    def direction(key,a,b,ordered):
        try:
            route = navmesh.route(context,token,a,b)
        except ValueError as exc:
            return dict(error=str(exc))
        points = route['points']
        offsets = [math.dist(a,points[0]),math.dist(b,points[-1])]
        distance = route['length']/100
        comparison = compare_projection(points,net,ordered,offsets,distance)
        if measure and 'skipped' not in comparison:
            comparison['obstacle'] = measure(points,recast=True)
        if on_mesh and key in on_mesh and 'skipped' not in comparison:
            sample = observation_point(on_mesh[key],points,a,b)
            if sample:
                comparison['observation'] = sample
        return dict(comparison,lengthM=round(distance,3),segment=route['segment'])
    return dict(gates=len(gates),forward=direction('forward',start,end,gates),
                reverse=direction('reverse',end,start,gates[::-1]))


def follows_plan(run):
    return bool(run.get('usesPlan') and not any(run['gaps']) and not run['blockedEnds'])


def clearance_check(net,baseline,expected,height,width,*,mesh=None,climb=40,on_mesh=None):
    trial = route_check(net,baseline['start'],baseline['end'],expected,True,height,width,
                        mesh=mesh,climb=climb,on_mesh=on_mesh)
    trial['clearanceCm'] = width
    for direction in ('forward','reverse'):
        before,after = baseline[direction],trial[direction]
        after['lostPlan'] = follows_plan(before) and not follows_plan(after)
    return trial


def recast_box_result(before,after,radius):
    """Classify a geometric comparison only when both continuous routes are supported."""
    for data in (before,after):
        if not data:
            return 'noRoute'
        if 'collisionBox' not in data:
            return 'noBox'
        surface = data['surface']
        if surface.get('skipped') or surface['offSegments'] or surface['offSamples']:
            return 'offMesh'
    inside = before['collisionBox']['insideCm']
    if not inside:
        return 'noCrossing'
    box = after['collisionBox']
    if box['insideCm']:
        return 'intersects'
    if box['clearanceXZCm']<radius:
        return 'belowRadius'
    # Use the same 1 cm evidence threshold as recorded walk comparisons in npc_trace.
    return 'grazing' if inside<=1 else 'cleared'


def box_terrain_offsets(box,terrain):
    """Signed distances to terrain. On a slope, world AABB height can overstate the step."""
    center,axes = box
    up = np.argmax(abs(axes[:,1])/np.linalg.norm(axes,axis=1))
    vertical = np.sign(axes[up,1])*axes[up]
    a,b = np.delete(axes,up,axis=0)
    extent = abs(axes).sum(0)
    nearby = ((terrain.max(1)>=center-extent)&(terrain.min(1)<=center+extent))[:,::2]
    terrain = terrain[nearby.all(1)]
    def offset(point):
        height = surface_at(terrain,*point,350)
        return None if height is None else round(float(point[1]-height),2)
    samples = []
    for i in (-1,0,1):
        for j in (-1,0,1):
            middle = center+i*a+j*b
            lower,upper = middle-vertical,middle+vertical
            samples.append(dict(xyz=lower.round(2).tolist(),deltaYcm=offset(lower),
                                topXYZ=upper.round(2).tolist(),topDeltaYcm=offset(upper)))
    return samples


def step_clearance(samples,climb):
    """Compare sampled top heights with the local profile, without inferring walkability."""
    heights = [s['topDeltaYcm'] for s in samples if s['topDeltaYcm'] is not None]
    return dict(climbCm=climb,minTopCm=min(heights,default=None),maxTopCm=max(heights,default=None),
                atOrBelowClimb=sum(h<=climb for h in heights),unknown=len(samples)-len(heights))


def obstacle_control(scene,net,links,tiles,mesh,start,end,identifier,on_mesh):
    """Keep the tile, edited ground, masks and remaining instances identical."""
    from npc_trace import resolve_obstacle,obstacle_check,TraceSurface
    context,key = tiles[0]
    check(all(other is context and token==key for other,token in tiles),
          'Multiple Recast tiles. Preview a shorter chain.')
    check(scene.nav_plan['obstacles'],'Enable objects and tree trunks in the NPC profile.')
    cp_id,disk,box = resolve_obstacle(net,None,identifier)
    uid = str(uuid.UUID(bytes_le=bytes.fromhex(cp_id[:32])))
    source = scene.moves.get(uid,{}).get('copyOf',uid)
    check(source in net.world.objects,'Missing obstacle in the active world.')
    _,_,_,_,model,kind,*_ = net.world.objects[source]
    check(kind=='tree' or (model and model not in context.missing),'Missing obstacle model.')
    before,token,original,missing = geometry(scene,context.center,compare=False,exclude_uid=uid)
    check(missing==context.missing,'Missing models differ between the Recast trials.')
    def measurement(triangles):
        surface = TraceSurface(triangles)
        def measure(points,*,recast=False):
            report = obstacle_check(points,disk,box)
            report['surface'] = surface.route_report(points,start,end,scene.nav_plan['climb'],recast=recast)
            return report
        return measure
    baseline = recast_control([(before,token)]*len(links),net,links,start,end,measure=measurement(original))
    current = measurement(mesh)
    result = dict(uid=uid,cpId=cp_id,radiusCm=scene.nav_plan['width'],collisionBox=box is not None,
                  without=baseline,missingModels=sorted(missing),evidence='localRecastSimulation')
    if box is not None:
        result['terrainSamples'] = box_terrain_offsets(box,before.terrain)
        result['stepClearance'] = step_clearance(result['terrainSamples'],scene.nav_plan['climb'])
    result['xnav'] = {direction:current(points) for direction,points in on_mesh.items()}
    return result,current


def chain_report(source,net,links,plan,tiles,mesh,start,end,*,scene=None,obstacle_id=None):
    expected = [entry['id'] for entry in links]
    height = plan['height']
    result = route_check(net,start,end,expected)
    result['withCircles'] = route_check(net,start,end,expected,True,height)
    on_mesh = {}
    result['withClearance'] = clearance_check(net,result['withCircles'],expected,height,plan['width'],
                                               mesh=mesh,climb=plan['climb'],on_mesh=on_mesh)
    if source is not None:
        result['sourceControl'] = source_control(source,net,links,start,end,height)
    measure = None
    if obstacle_id is not None:
        trial,measure = obstacle_control(scene,net,links,tiles,mesh,start,end,obstacle_id,on_mesh)
    result['recast'] = recast_control(tiles,net,links,start,end,on_mesh,measure=measure)
    if obstacle_id is not None:
        trial['recastBoxResult'] = {d:recast_box_result(trial['without'][d].get('obstacle'),
                                    result['recast'][d].get('obstacle'),plan['width']) for d in ('forward','reverse')}
        result['obstacleTrial'] = trial
    return result


def check_chains(source,net,created,scene,probe=None,obstacle_id=None):
    plan = scene.nav_plan
    pairs = plan['links']
    tiles = [entry.pop('recastTile') for entry in created]
    meshes = [entry.pop('recastMesh') for entry in created]
    first,number = 0,0
    for i in range(len(created)):
        if continues(created,pairs,i):
            continue
        number += 1
        mesh = meshes[first] if all(m is meshes[first] for m in meshes[first:i+1]) else None
        inputs = source,net,created[first:i+1],plan,tiles[first:i+1],mesh
        result = chain_report(*inputs,pairs[first][0],pairs[i][1])
        if probe and probe[0]==number:
            result['custom'] = chain_report(*inputs,probe[1],probe[2],scene=scene,obstacle_id=obstacle_id)
        yield dict(firstLink=first+1,lastLink=i+1,**result)
        first = i+1


def check_endpoints(pair,points,direction):
    for label,requested,p in zip('AB',pair,(points[0],points[-1])):
        distance = math.dist(requested,p)
        if distance>90:
            xyz = ' / '.join(str(round(v,1)) for v in p)
            raise ValueError(f'XNAV · {direction} · {label} · {distance:.2f} cm > 90 cm · ΔY {p[1]-requested[1]:+.2f} cm · '
                             f'Recast XYZ (cm) {xyz} · punkt poza siatką. Sprawdź piętro i zaznacz punkt ponownie na aktualnym terenie.')


def chain_center(pairs,index,center):
    """Keep connected links on one Recast tile when the complete chain fits."""
    a,b = pairs[index]
    points = [a,b]
    margin = RADIUS-1000
    for i in range(index+1,len(pairs)):
        if pairs[i][0]!=points[-1]:
            break
        points.append(pairs[i][1])
    def covers(origin):
        return all(abs(p[k]-origin[j])<=margin for p in points for j,k in enumerate((0,2)))
    if center is not None and covers(center):
        return center
    first = [round((a[k]+b[k])/2) for k in (0,2)]
    if covers(first):
        return first
    middle = [round((min(p[k] for p in points)+max(p[k] for p in points))/2) for k in (0,2)]
    if covers(middle):
        return middle
    # Long chains still need several tiles. Reuse the current one while possible.
    if center is not None and all(abs(p[k]-center[j])<=margin for p in (a,b) for j,k in enumerate((0,2))):
        return center
    return first


def connections(s,edits,missing):
    net = s.catalog.navigation
    zones = net.zones.copy()
    templates = {}
    created = []
    width = s.nav_plan['width']
    center = None
    builds = 0
    pairs = s.nav_plan.get('links',[])
    for index,pair in enumerate(pairs,1):
        try:
            # Reuse the same tile and elevation samples along a chain of nearby links.
            proposed = chain_center(pairs,index-1,center)
            if proposed!=center:
                center = proposed
                context,token,mesh,absent = geometry(s,center,compare=False)
                missing.update(absent)
                builds += 1
            forward = navmesh.route(context,token,*pair)
            points = forward['points']
            check_endpoints(pair,points,'A → B')
            reverse = navmesh.route(context,token,*reversed(pair))
            check_endpoints(pair,reverse['points'][::-1],'B → A')
            a,b = anchor(zones,points[0],width),anchor(zones,points[-1],width)
            check(a is not None,'XNAV · ustaw A w istniejącej strefie AI. Włącz widok sieci AI.')
            check(a!=b,'XNAV · oba punkty leżą w jednej strefie. Wybierz cel poza jej granicą.')
            template = templates.get(a,a)
            layer = net.owners[template]
            path = next((k for k in net.paths if net.owners[k]==layer),None)
            check(path and layer.lower().endswith('.node'),'XNAV · brak wzorca ścieżki w warstwie startowej. Wybierz inną strefę początkową.')
            def identity(kind):
                return uuid.uuid5(uuid.NAMESPACE_URL,json.dumps([s.meta['id'],kind,pair])).bytes_le
            new_zone = b is None
            if new_zone:
                b = identity('zone')
                walls = landing_walls(context.walls,points[-1])
                landing_info = {}
                zones[b] = landing(zones,mesh,points[-1],width,walls,landing_info)
                templates[b] = template
                edits[layer].append(dict(kind='zone',id=guid(b),template=guid(template),points=zones[b]))
            key = identity('link')
            links = [guid(a),guid(b)]
            check(not any(set(r['links'])==set(links) for r in created),'XNAV · to połączenie już jest na liście.')
            for existing,(_,ids) in net.paths.items():
                if set(ids)=={a,b} or {zone for zone,_ in net.portals.get(existing,())}=={a,b}:
                    raise ValueError('XNAV · strefy są już połączone w grze. '+guid(existing))
            points = trim_path(points,zones[a],zones[b],width)
            edits[layer].append(dict(kind='link',template=guid(path),id=guid(key),links=links,
                                     width=width,points=points))
            created.append(dict(id=guid(key),links=links,newZone=new_zone,points=points,recastPoints=forward['points'],recastMesh=mesh,
                                recastTile=(context,token),forwardM=round(forward['length']/100,3),reverseM=round(reverse['length']/100,3)))
            if new_zone:
                created[-1].update(landingWalls=walls,landing=landing_info)
        except ValueError as exc:
            raise ValueError(f'A–B #{index} · {exc}') from exc
    return created,builds


def check_probe(plan,index,start,end):
    check(navmesh.vector(start) and navmesh.vector(end),'Invalid route endpoints.')
    check(math.dist(start,end)>=100,'Trace endpoints must be at least 1 m apart.')
    check(1<=index<=len(plan.get('links',[])),'Invalid XNAV chain number.')


def installed_preview(installed,index,start,end,obstacle_id=None):
    """Use the verified installed layers as-is. Replaying moves would duplicate the obstacle."""
    from types import SimpleNamespace
    from npc_trace import planned_chain
    plan = navmesh.validate(installed.nav_plan)
    check_probe(plan,index,start,end)
    chain,net,_ = planned_chain(installed,index)
    first,last = chain['firstLink']-1,chain['lastLink']
    links = installed.report['connections'][first:last]
    center = None
    for i in range(last):
        proposed = chain_center(plan['links'],i,center)
        check(i<=first or proposed==center,'Multiple Recast tiles. Preview a shorter chain.')
        center = proposed
    scene = SimpleNamespace(catalog=installed.catalog,nav_plan=plan,sculpt=[],moves={})
    context,key,mesh,missing = geometry(scene,center,compare=False)
    custom = chain_report(None,net,links,plan,[(context,key)]*len(links),mesh,start,end,
                          scene=scene,obstacle_id=obstacle_id)
    custom['missingModels'] = sorted(missing)
    routes = list(installed.report['routeChecks'])
    routes[index-1] = dict(routes[index-1],custom=custom)
    return dict(installed.report,routeChecks=routes,enabled=True,installed=True)


def rebuild(s,*,probe=None,obstacle_id=None):
    if probe:
        check_probe(s.nav_plan,*probe)
    net = s.catalog.navigation
    check(net.map_file and net.zones and net.portals,'Missing NavigationMap.xnav or world zones.')
    areas = tiles(s)
    blocks,changes,interrupted,inconsistent = [],{},set(),set()
    lost_area,gained_area = 0,0
    missing = set()
    for (i,j),marks in sorted(areas.items()):
        x,z = i*STEP,j*STEP
        center = [x+STEP//2,z+STEP//2]
        (base,old),(floor,new),absent = geometry(s,center)
        missing.update(absent)
        clip = shapely.box(x,z,x+STEP,z+STEP)
        scope = shapely.union_all([shapely.Point(a,c).buffer(r) for a,b,c,r in marks]).intersection(clip)
        before,after = footprint(old,scope),footprint(new,scope)
        lost = before.difference(after).buffer(-8).buffer(8).simplify(8)
        lost_area += lost.area
        gained_area += after.difference(before).area
        blocks.extend(zone_blocks(net,lost,base,old,s.meta['id']))
        for key,(points,links) in net.paths.items():
            route,ends = net.path_geometry(key)
            if any(k not in net.zones for k in ends):
                continue
            line = shapely.LineString([(a,c) for a,b,c in route])
            if not lost.is_empty and line.intersects(lost):
                interrupted.add(guid(key))
            if key not in net.portals or tuple(links)!=ends:
                # Updating such a .node could overwrite different XNAV portal IDs.
                if line.intersects(scope) or shapely.LineString([(a,c) for a,b,c in points]).intersects(scope):
                    inconsistent.add(guid(key))
                continue
            for n,(a,b,c) in enumerate(points):
                if not x<=a<x+STEP or not z<=c<z+STEP or not scope.covers(shapely.Point(a,c)):
                    continue
                prev = surface_at(base,a,b,c,90)
                if prev is None:
                    continue
                height = surface_at(floor,a,prev,c,550)
                if height is None or abs(height-prev)<1:
                    continue
                changes.setdefault(key,[0]*len(points))[n] = round(height-prev,3)
    edits = defaultdict(list)
    for key,dy in sorted(changes.items()):
        points = net.paths[key][0]
        edits[net.owners[key]].append(dict(id=guid(key),dy=dy,y=[p[1]+d for p,d in zip(points,dy)]))
    created,builds = connections(s,edits,missing)
    circles = moved_circles(s)
    output,circle_report = encode_map(net,blocks,edits,circles,s.nav_plan['obstacles']) if blocks or edits or circles else ({},[])
    for row in circle_report:
        uid = row['uid']
        source = s.moves.get(uid,{}).get('copyOf',uid)
        if source in s.catalog.world.objects:
            row['name'] = s.catalog.world.objects[source][2]
    routes = []
    if created:
        exported = exported_network(net,output)
        check_approaches(exported,created,s.nav_plan)
        routes = list(check_chains(net,exported,created,s,probe,obstacle_id))
    if probe:
        check(probe[0]<=len(routes),'Invalid XNAV chain number.')
    report = dict(tiles=len(areas)+builds,paths=len(changes),blocks=len(blocks),circles=circle_report,interrupted=sorted(interrupted),
                  assignObstacles=s.nav_plan['obstacles'],
                  lostM2=round(lost_area/10000,2),gainedM2=round(gained_area/10000,2),
                  inconsistent=sorted(inconsistent),connections=created,routeChecks=routes,newZones=sum(r['newZone'] for r in created),
                  missing=len(missing),missingModels=sorted(missing),files=list(output))
    return report,output


def compile_project(s):
    key = hashlib.sha256(json.dumps([s.meta['id'],s.nav_plan,s.sculpt,s.moves],sort_keys=True).encode()).digest()
    if getattr(s,'nav_cache_key',None)!=key:
        s.nav_result = rebuild(s)
        s.nav_cache_key = key
    return s.nav_result
