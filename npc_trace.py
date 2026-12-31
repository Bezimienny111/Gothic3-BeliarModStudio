"""Compare sampled feet with planned XNAV corridors. No inference about AI decisions."""
import csv
import io
import math
import re
import statistics
import uuid
from dataclasses import dataclass
from pathlib import Path

from formats import check
from game_saves import path_sample, point
from navigation import contains, guid


LEGS = {'work-rest':(1,2),'work-sleep':(1,3),'rest-sleep':(2,3)}


def routine_control(studio,npc,leg,file=None,actor=None):
    """Use only the source world's active routine and existing XNAV, before project edits."""
    scene = studio.catalog.scene
    check(isinstance(npc,str) and npc.strip() and isinstance(leg,str) and leg in LEGS,'Podaj nazwę NPC i wybierz odcinek rutyny.')
    check(file is not None or actor is None,'Wybierz nagranie przed podaniem ID postaci.')
    matches = scene.by_name.get(npc.strip().lower(),[])
    check(len(matches)==1,'Nie udało się wskazać jednej postaci. Sprawdź nazwę NPC i aktywne warstwy świata.')
    uid = matches[0]
    entry = scene.read(uid)
    check(entry['name'].lower()!='pc_hero' and 'routines' in entry['fields'],'Wybierz postać z nawigacją inną niż bohater.')
    routine = entry['fields']['routines']
    rows = [r for r in routine['rows'] if r[0]==routine['active']]
    check(len(rows)==1,'Sprawdź, czy tylko jedna rutyna ma nazwę wskazaną jako aktywna.')
    a,b = (scene.points.get(rows[0][j]) for j in LEGS[leg])
    check(a and b,'Brakuje punktu rutyny w świecie. Wybierz inny odcinek lub sprawdź warstwy moda.')
    start,end = point(a[1]),point(b[1])
    check(math.dist(start,end)>=100,'Wybierz różne punkty rutyny oddalone o co najmniej 1 m.')
    net = studio.catalog.navigation
    forward,reverse = net.route(start,end,True),net.route(end,start,True)
    for walk in (forward,reverse):
        check(not walk['blockedEnds'] and not any(walk['gaps']),'Punkt rutyny jest zablokowany lub przesunięty poza strefę. Sprawdź go na mapie.')
        check(walk['pathIds'] and walk['distance']<=1000,'Wybierz odcinek do 1 km przechodzący przez istniejącą ścieżkę między strefami.')
    check(forward['pathIds']==reverse['pathIds'][::-1] and forward['zoneIds']==reverse['zoneIds'][::-1],
          'Powrót prowadzi przez inne ścieżki lub strefy. Wybierz inny odcinek do porównania.')
    gates = ordered_gates(forward['pathIds'],forward['zoneIds'])
    for walk,order in ((forward,gates),(reverse,gates[::-1])):
        check(len(projected_gates(walk['points'],net,order))==len(order),'Symulacja pomija punkt kontrolny. Sprawdź piętro i szerokość przejścia.')
    identity = guid(uuid.UUID(uid).bytes_le)
    result = dict(name=entry['name'],uid=uid,cpId=identity,routine=routine['active'],leg=leg,
                  start=start,end=end,pointNames=[a[0],b[0]],expected=gates,
                  forwardM=forward['distance'],reverseM=reverse['distance'],evidence='sourceSimulation')
    if file is not None:
        result['observation'] = routine_observation(file,actor,net,result)
    return result


def routine_observation(file,actor,net,control):
    paths = {key for kind,key in control['expected'] if kind=='path'}
    positions = []
    nearest = {}

    def capture():
        for row in samples(file):
            if len(row)==5:
                check(row[4]['actorId']==control['cpId'],'ID postaci w nagraniu CP jest inne. Sprawdź nazwę NPC i wersję świata.')
                if row[4]['path'] in paths:
                    positions.append((row[4]['path'],row[3]))
            elif actor is None:
                # Session IDs cannot be mapped to NPC names from positions alone.
                a,b = nearest.get(row[2],(math.inf,math.inf))
                nearest[row[2]] = (min(a,math.dist(row[3],control['start'])),
                                   min(b,math.dist(row[3],control['end'])))
            yield row

    report = analyze(capture(),control['start'],control['end'],net,control['expected'],actor=actor)
    if report['classicActorId']:
        report['alignment'] = path_alignment(net,positions)
    elif not report['onlyActor']:
        closest = sorted(nearest,key=lambda uid:(max(nearest[uid]),sum(nearest[uid]),uid))[:8]
        return dict(evidence='actorSelection',actorCount=len(nearest),
                    candidates=[dict(actor=uid,aCm=round(nearest[uid][0],1),bCm=round(nearest[uid][1],1))
                                for uid in closest],routeVerified=False,installationVerified=False)
    return report


def path_alignment(net,positions):
    """Measure offsets on matching paths even if neither routine endpoint was reached."""
    heights = []
    for identifier,xyz in positions:
        sample = path_sample(net,bytes.fromhex(identifier[:32]),xyz)
        if sample:
            heights.append(sample['heightDeltaCm'])
    result = dict(references=len(positions),insideXZ=len(heights),within65=sum(abs(h)<=65 for h in heights))
    if heights:
        result['heightCm'] = dict(min=min(heights),median=round(statistics.median(heights),2),max=max(heights))
    return result


def tick_actor(stream,name):
    """The slowest NPC column is sparse. Never guess an ID from nearby positions."""
    check(isinstance(name,str) and name and not any(c.isspace() for c in name),'Specify one Adanos NPC name.')
    rows = csv.DictReader(stream,delimiter='\t')
    check(rows.fieldnames and rows.fieldnames[0]=='tick' and len(set(rows.fieldnames))==len(rows.fieldnames)
          and {'slowest_npc','slowest_npc_state'}<=set(rows.fieldnames),'Expected Adanos sim-ticks.tsv.')
    names = {}
    states = {}
    previous = -1
    actor = None
    for row in rows:
        tick = int(row['tick'])
        check(tick>previous,'Expected one session with increasing simulation ticks.')
        previous = tick
        state = row['slowest_npc_state'] or ''
        label,_,detail = state.partition(' ')
        if not label or not row['slowest_npc']:
            continue
        uid = int(row['slowest_npc'])
        if not 0<uid<=100000:
            continue
        names.setdefault(uid,set()).add(label.casefold())
        if label.casefold()!=name.casefold():
            continue
        check(actor in (None,uid),'Multiple session IDs for this name. Select --actor manually.')
        actor = uid
        summary = states.setdefault(detail,dict(firstTick=tick,lastTick=tick,count=0))
        summary['lastTick'] = tick
        summary['count'] += 1
    check(actor is not None,'NPC absent from slowest_npc_state. Select --actor manually.')
    check(len(names[actor])==1,'Conflicting names for the same session ID.')
    return dict(name=name,actor=actor,states=states,evidence='slowest_npc_state')


def named_actor(file,name):
    path = Path(file)
    with path.open('rb') as trace:
        check(trace.readline(128).rstrip()==b'beliar-npc-v1\tadanos\t1.3.1 (1e5bb572)',
              '--actor-name needs an Adanos recording.')
    matches = [p for p in (path.parent/'sim-ticks.tsv',path.parent/'Session'/'sim-ticks.tsv') if p.is_file()]
    check(len(matches)==1,'Keep one matching sim-ticks.tsv beside the recording or in its Session folder.')
    ticks, = matches
    check(ticks.stat().st_size<=32*1024**2,'Oversized sim-ticks.tsv.')
    with ticks.open(encoding='utf-8-sig',newline='') as stream:
        return ticks,tick_actor(stream,name)


def samples(file):
    with (io.BytesIO(file) if isinstance(file,bytes) else Path(file).open('rb')) as stream:
        header=stream.readline(128).rstrip()
        routine=header==b'beliar-npc-v2\tclassic\t1.75.20108.14'
        classic=routine or header==b'beliar-npc-v1\tclassic\t1.75.20108.14'
        columns=b'frame\tms\tactor\tx_cm\ty_cm\tz_cm'
        if classic:
            columns+=b'\tactor_id\tzone_id\tpath_id\tlast_obstacle_id'
        if routine:
            columns+=b'\twork_id\tdestination_id\ton_destination\troutine_hex'
        check((classic or header==b'beliar-npc-v1\tadanos\t1.3.1 (1e5bb572)') and
              stream.readline(256).rstrip()==columns,'Unknown NPC trace header.')
        width=len(columns.split(b'\t'))
        frame,ms,seen = 0,-1,set()
        identity=None
        while raw:=stream.readline(640 if routine else 256):
            check(raw.endswith(b'\n') and stream.tell()<=34*1024**2,'Truncated or oversized NPC trace.')
            fields=raw.rstrip(b'\r\n').split(b'\t')
            check(len(fields)==width,'Invalid NPC trace columns.')
            n,t,actor,x,y,z = map(int,fields[:6])
            check(1<=n<=30001 and n>=frame and 0<=t<=600000 and 0<actor<=100000,'Invalid trace sample.')
            if n>frame:
                check(t>ms,'Non-increasing trace time.')
                frame,ms = n,t
                seen.clear()
            check(t==ms and actor not in seen,'Inconsistent NPC frame.')
            seen.add(actor)
            row=n,t,actor,point([x,y,z])
            if classic:
                ids=fields[6:12]
                check(all(s==b'-' or (re.fullmatch(b'[0-9A-F]{40}',s) and int(s,16)) for s in ids),
                      'Invalid CP property ID.')
                npc,zone,path,obstacle,*points=(s.decode('ascii') if s!=b'-' else None for s in ids)
                check(actor==1 and npc and identity in (None,npc),'Missing or changed CP actor.')
                identity=npc
                refs=dict(actorId=npc,zone=zone,path=path,lastObstacle=obstacle)
                if routine:
                    flag,name=fields[12:]
                    check(flag in (b'0',b'1') and (name==b'-' or re.fullmatch(b'(?:[0-9A-F]{2}){1,127}',name)),
                          'Invalid CP routine sample.')
                    label=bytes.fromhex(name.decode('ascii')).decode('latin1') if name!=b'-' else None
                    refs['routine']=dict(name=label,workId=points[0],destinationId=points[1],onDestination=flag==b'1')
                row+=(refs,)
            yield row


def chain(studio,index,start=None,end=None):
    """Keep the exported gates even when the actor starts and stops beyond the link endpoints."""
    check((start is None)==(end is None),'Specify both observation endpoints or leave both blank.')
    if start is not None:
        check(math.dist(point(start),point(end))>=100,'Trace endpoints must be at least 1 m apart.')
    route,net,gates = planned_chain(studio,index)
    if start is None:
        start,end = route['start'],route['end']
    return start,end,net,gates


@dataclass
class DeployedNavigation:
    """Read-only input for route checks when the project is already installed."""
    catalog: object
    report: dict
    adanos: str
    instances: dict = None
    nav_plan: dict = None


def planned_chain(studio,index):
    import native_navigation
    check(type(index)==int and index>0,'Invalid XNAV chain number.')
    if isinstance(studio,DeployedNavigation):
        report,net = studio.report,studio.catalog.navigation
    else:
        check(studio.signature==studio.catalog.signature,'XNAV · Zmienione źródła projektu.')
        check(studio.nav_plan.get('native') and studio.nav_plan.get('links'),'Enable XNAV and add a path first.')
        report,output = native_navigation.compile_project(studio)
        net = native_navigation.exported_network(studio.catalog.navigation,output)
    check(1<=index<=len(report['routeChecks']),'Invalid XNAV chain number.')
    route = report['routeChecks'][index-1]
    links = report['connections'][route['firstLink']-1:route['lastLink']]
    gates = chain_gates(links)
    check(gates and all(bytes.fromhex(key[:32]) in (net.paths if kind=='path' else net.zones)
                        for kind,key in gates),'XNAV · Brak punktu kontrolnego w aktywnej sieci.')
    landings = [(i,link['links'][1]) for i,link in enumerate(links,route['firstLink']) if link.get('newZone')]
    check(all(bytes.fromhex(key[:32]) in net.zones for _,key in landings),
          'XNAV · Brak nowej strefy w aktywnej sieci. Sprawdź projekt i wdrożone warstwy.')
    return dict(route,landingLinks=landings),net,gates


def chain_gates(links):
    return ordered_gates([link['id'] for link in links],[link['links'][0] for link in links])


def ordered_gates(paths,zones):
    gates = []
    for i,key in enumerate(paths):
        if i:
            gates.append(('zone',zones[i]))
        gates.append(('path',key))
    return gates


def route_probes(points):
    """Probe a simulated path every 10 cm or less, without inventing NPC timestamps."""
    yield points[0]
    for a,b in zip(points,points[1:]):
        # Detour can snap two nearby endpoints to the same point.
        steps = max(1,math.ceil(math.dist(a,b)/10))
        for i in range(1,steps+1):
            yield [u+(v-u)*i/steps for u,v in zip(a,b)]


def endpoint_radius(distance):
    return min(70,distance*.2)


def observation_point(xnav,recast,start,end):
    """Find an interior XNAV sample farthest in XZ from the unrestricted route."""
    import shapely
    radius = endpoint_radius(math.dist(start,end))
    samples = [p for p in route_probes(xnav) if min(math.dist(p,start),math.dist(p,end))>radius]
    if not samples or len(recast)<2:
        return None
    line = shapely.LineString([p[::2] for p in recast])
    if not line.length:
        return None
    points = shapely.points([p[::2] for p in samples])
    distances = shapely.distance(points,line)
    index = int(distances.argmax())
    gap = round(float(distances[index]),2)
    if not gap:
        return dict(maxXZCm=0)
    nearest = line.interpolate(line.project(points[index]))
    return dict(maxXZCm=gap,xnavXYZCm=[round(float(v),1) for v in samples[index]],
                recastXZCm=[round(v,1) for v in nearest.coords[0]])


def projected_gates(points,net,gates):
    probes = ((None,None,xyz,None) for xyz in route_probes(points))
    return [hit['id'] for hit in checkpoints(probes,net,gates)]


def path_footprint(net,key):
    """Match path_sample's linear radius and flat ends in XZ, including bends."""
    import shapely
    points = net.path_geometry(key)[0]
    widths = net.path_radii[key]
    strips = []
    for i,(a,b) in enumerate(zip(points,points[1:])):
        distance = math.dist(a[::2],b[::2])
        if not distance:
            continue
        x,z = (b[2]-a[2])/distance,(a[0]-b[0])/distance
        corners = [(a,widths[i]),(b,widths[i+1]),(b,-widths[i+1]),(a,-widths[i])]
        strip = shapely.Polygon([(p[0]+x*r,p[2]+z*r) for p,r in corners])
        if strip.is_valid and strip.area:
            strips.append(strip)
    return shapely.union_all(strips)


def nearest_missed_samples(track,net,gates,missing):
    """Keep actual frame coordinates separate from straight interpolation between frames."""
    import shapely
    xz = [p[::2] for _,_,p,_ in track]
    samples = shapely.points(xz)
    line = shapely.LineString(xz)
    for number in missing:
        kind,identifier = gates[number-1]
        key = bytes.fromhex(identifier[:32])
        area = (path_footprint(net,key) if kind=='path' else
                shapely.Polygon([p[::2] for p in net.zones[key]]))
        if area.is_empty or not area.is_valid:
            continue
        distances = shapely.distance(samples,area)
        i = int(distances.argmin())
        _,ms,xyz,_ = track[i]
        yield dict(number=number,kind=kind,ms=ms,xyz=xyz,distanceXZCm=round(float(distances[i]),2),
                   interpolatedXZCm=round(line.distance(area),2))


def compare_projection(points,net,gates,offsets,length_m,*,zone_details=False):
    """Apply identical limits to local Recast routes and saved Adanos meshes."""
    if length_m==0:
        return dict(skipped='collapsed')
    if offsets is not None and max(offsets)>65:
        return dict(skipped='offset')
    if length_m>1000:
        return dict(skipped='length')
    hits = projected_gates(points,net,gates)
    missing = missed_gates(gates,hits,lambda gate: projected_gates(points,net,[gate]))
    comparison = dict(checkpoints=hits,allCheckpoints=len(hits)==len(gates),missedCheckpoints=missing)
    # Measure the continuous line in plan view. A near miss must never count as a hit.
    zones = [(n,key) for n,(kind,key) in enumerate(gates,1) if kind=='zone']
    paths = [(n,gates[n-1][1]) for n in missing if gates[n-1][0]=='path']
    if zones or paths:
        import shapely
        line = shapely.LineString([(x,z) for x,y,z in points])
        for n,key in paths:
            corridor = path_footprint(net,bytes.fromhex(key[:32]))
            if not corridor.is_empty:
                comparison.setdefault('pathGaps',[]).append(dict(number=n,distanceXZCm=round(line.distance(corridor),2),
                    insideXZCm=round(line.intersection(corridor).difference(corridor.boundary).length,2)))
        if zone_details:
            samples = shapely.points([p[::2] for p in route_probes(points)])
        for n,key in zones:
            polygon = shapely.Polygon([(x,z) for x,y,z in net.zones[bytes.fromhex(key[:32])]])
            gap = line.distance(polygon)
            if n in missing:
                comparison.setdefault('zoneGaps',[]).append(dict(number=n,distanceXZCm=round(gap,2)))
            if not polygon.is_valid:
                continue
            inside = 0
            if gap==0:
                # A line along the boundary has no interior coverage. Do not
                # upgrade a near miss or a different floor to a checkpoint hit.
                inside = line.intersection(polygon).difference(polygon.boundary).length
                if 0<inside<10:
                    comparison.setdefault('shortCrossings',[]).append(dict(number=n,insideXZCm=round(inside,2)))
            if zone_details:
                depth = shapely.distance(samples[shapely.contains(polygon,samples)],polygon.boundary)
                comparison.setdefault('zones',[]).append(dict(number=n,insideXZCm=round(inside,2),
                    gapXZCm=round(gap,2),deepestSampleXZCm=round(float(depth.max(initial=0)),2)))
    return comparison


def missed_gates(gates,hits,observed,extra=None):
    """Count from the departure side. A failed sequence can still cover later gates."""
    missing = []
    for i,gate in enumerate(gates[len(hits):],len(hits)+1):
        samples = observed(gate)
        if not samples:
            missing.append(i)
        elif extra is not None:
            extra.append(dict(samples[0],number=i))
    return missing


def checkpoints(track,net,gates,require_reference=False):
    """Require a separate observation per path and intermediate zone, in travel order."""
    hits = []
    for _,ms,xyz,refs in track:
        if len(hits)==len(gates):
            break
        # A repeated pose at a shared boundary cannot document movement into the next gate.
        if hits and xyz==hits[-1]['xyz']:
            continue
        kind,identifier = gates[len(hits)]
        if require_reference and refs[kind]!=identifier:
            continue
        key = bytes.fromhex(identifier[:32])
        if kind=='path':
            position = path_sample(net,key,xyz)
            if not position or abs(position['heightDeltaCm'])>65:
                continue
        else:
            polygon = net.zones[key]
            if not contains(polygon,xyz[0],xyz[2]) or abs(xyz[1]-sum(p[1] for p in polygon)/len(polygon))>65:
                continue
        hit=dict(kind=kind,id=identifier,ms=ms,xyz=xyz)
        if refs:
            hit.update(zoneId=refs['zone'],pathId=refs['path'])
        hits.append(hit)
    return hits


def box_crossing(points,shape):
    """Clip each 3D segment against the open unit box in the shape's own axes."""
    from itertools import product
    import numpy as np
    import shapely
    centre,axes = shape
    xyz = np.asarray(points,dtype=float)
    local = (xyz-centre) @ np.linalg.inv(axes)
    origin,delta = local[:-1],np.diff(local,axis=0)
    parallel = np.abs(delta)<1e-10
    moving = np.where(parallel,1,delta)
    a,b = (-1-origin)/moving,(1-origin)/moving
    enter = np.maximum(0,np.where(parallel,-np.inf,np.minimum(a,b)).max(axis=1))
    leave = np.minimum(1,np.where(parallel,np.inf,np.maximum(a,b)).min(axis=1))
    valid = ~np.any(parallel & (np.abs(origin)>=1-1e-10),axis=1)
    lengths = np.linalg.norm(np.diff(xyz,axis=0),axis=1)
    inside = np.where(valid,np.maximum(0,leave-enter)*lengths,0)
    # Project all eight corners, including the upper face of a tilted box.
    corners = centre + np.array(list(product((-1,1),repeat=3))) @ axes
    footprint = shapely.MultiPoint(corners[:,[0,2]]).convex_hull
    line = shapely.LineString(xyz[:,[0,2]])
    return dict(insideCm=round(float(inside.sum()),2),
                clearanceXZCm=round(line.distance(footprint),2),
                heightCm=round(float(2*np.abs(axes[:,1]).sum()),2))


def disk_margin(a,b,disk):
    x,_,z,radius = disk
    dx,dz = b[0]-a[0],b[2]-a[2]
    t = ((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz or 1)
    t = max(0,min(1,t))
    return math.hypot(a[0]+t*dx-x,a[2]+t*dz-z)-radius


def paired_margin(a,b,disks):
    """Minimise XZ distance to the segment minus radius along the two-disk hull."""
    first,last = disks
    dx,dz,dr = (last[i]-first[i] for i in (0,2,3))
    length = math.hypot(dx,dz)
    best = min(disk_margin(a,b,first),disk_margin(a,b,last))
    if length<=abs(dr):  # One disk contains the other, including coincident centres.
        return best
    ux,uz = dx/length,dz/length
    # Where the closest point is a segment endpoint, minimise against that endpoint.
    slope = dr/math.sqrt((length-dr)*(length+dr))
    for p in (a,b):
        x,z = p[0]-first[0],p[2]-first[2]
        along,across = ux*x+uz*z,abs(ux*z-uz*x)
        t = along+slope*across
        if 0<t<length:
            best = min(best,math.hypot(t-along,across)-first[3]-dr*t/length)
    # With an interior projection the objective is piecewise linear at the crossing.
    sx,sz = b[0]-a[0],b[2]-a[2]
    cross = dx*sz-dz*sx
    if cross:
        x,z = a[0]-first[0],a[2]-first[2]
        t = (x*sz-z*sx)/cross
        u = (x*dz-z*dx)/cross
        if 0<t<1 and 0<=u<=1:
            best = min(best,-first[3]-t*dr)
    return best


def obstacle_check(points,obstacle,shape=None):
    """Check line segments as well as samples. Reject apparent bypasses on another floor."""
    paired = len(obstacle)==2
    y = obstacle[0][1] if paired else obstacle[1]
    def margin(a,b):
        return paired_margin(a,b,obstacle) if paired else disk_margin(a,b,obstacle)
    direct = margin(points[0],points[-1])
    closest = math.inf
    near = False
    local_level = True
    for a,b in zip(points,points[1:]):
        gap = margin(a,b)
        closest = min(closest,gap)
        # A routine can start down a slope. Check both ends of each segment near the footprint.
        if gap<=100:
            near = True
            local_level &= bool(max(abs(a[1]-y),abs(b[1]-y))<=65)
    level = all(abs(p[1]-y)<=65 for p in points)
    direct,closest = round(float(direct),2),round(float(closest),2)
    result = dict(directCm=direct,traceCm=closest,sameLevel=level,
                  nearLevel=near and local_level,around=level and direct < -1 and closest > 1)
    if shape is not None:
        result['collisionBox'] = box_crossing(points,shape)
    return result


def routine_match(state,rows):
    """Compare live CP identifiers with an edited actor's routine, retaining unknown targets."""
    matches=[row for row in rows if row[0]==state['name']]
    if len(matches)!=1:
        return dict(known=False)
    points=[guid(uuid.UUID(key).bytes_le) if key else None for key in matches[0][1:4]]
    target=state['destinationId']
    return dict(known=True,workMatches=state['workId']==points[0] if state['workId'] and points[0] else None,
                destinationMatches=target in points if target and any(points) else None)


def trace_circle(net,identifier):
    """Resolve a world UUID or a CP property ID using the same XNAV as the checkpoints."""
    check(net is not None and isinstance(identifier,str),'Select a project chain and an obstacle ID.')
    if re.fullmatch(r'[0-9a-fA-F]{32}00000000',identifier):
        key = bytes.fromhex(identifier[:32])
    else:
        check(re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',identifier),
              'Invalid obstacle UUID or CP ID.')
        key = uuid.UUID(identifier).bytes_le
    circle = net.circle_data()[0].get(key)
    check(circle is not None,'Brak koła NegCircle dla tego obiektu. Sprawdź projekt i warstwę XNAV.')
    if len(circle[1])==2:
        # The two XYZ centres may be high above the feet. Use the XNAV object level.
        return guid(key),[[x,circle[4],z,r] for (x,_,z),r in zip(circle[1],circle[2],strict=True)]
    return guid(key),[*circle[1][0],circle[2][0]]


def resolve_obstacle(net,obstacle,obstacle_id):
    shape = None
    if obstacle_id is not None:
        from scenery import collision_box
        check(obstacle is None,'Choose an obstacle ID or manual coordinates.')
        obstacle_id,obstacle = trace_circle(net,obstacle_id)
        uid = str(uuid.UUID(bytes_le=bytes.fromhex(obstacle_id[:32])))
        shape = collision_box(net.world,uid)
    if obstacle is not None:
        disks = obstacle if obstacle_id and len(obstacle)==2 else [obstacle]
        for disk in disks:
            check(isinstance(disk,list) and len(disk)==4 and type(disk[3]) in (int,float),'Invalid obstacle.')
            point(disk[:3])
            check(0<disk[3]<=10000,'Invalid obstacle radius.')
    return obstacle_id,obstacle,shape


def departure_projections(route,key,net,gates):
    """Compare variants against the same ordered gates, once per direction."""
    angle = route.get(key+'AnyAngle',{})
    if not gates or key+'Error' in route or not (angle or route.get(key+'Departures')):
        return {}
    def summary(points,length,offsets):
        trial = compare_projection(points,net,gates,offsets,length,zone_details=True)
        if 'skipped' in trial:
            return None
        return dict(ordered=len(trial['checkpoints']),total=len(gates),missed=trial['missedCheckpoints'],
                    zones=trial.get('zones',[]),pathGaps=trial.get('pathGaps',[]))
    offsets = [v['distance'] for v in route[key+'OffsetsCm'].values()]
    result = {0:summary(route[key+'PointsCm'],route[key+'M'],offsets)}
    if 'points' in angle:
        result['anyAngle'] = summary(angle['points'],angle['lengthM'],offsets)
    for row in route.get(key+'Departures',()):
        if 'points' in row:
            # departure_trials has already checked both endpoint offsets.
            projected = summary(row['points'],row['lengthM'],None)
            if projected and row.get('approach'):
                full = row['approach']+row['points']
                length = sum(math.dist(a,b) for a,b in zip(full,full[1:]))/100
                complete = summary(full,length,None)
                if complete:
                    projected['withApproach'] = complete
            result[row['shiftCm']] = projected
    return result


def trace_route(*args):
    """Keep the geometry from the same cache read as the Detour query local to the analysis."""
    import adanos_nav
    import numpy as np
    surfaces = {}
    route = adanos_nav.check_route(*args,departures=True,surfaces=surfaces)
    if surfaces:
        route['surface'] = TraceSurface(np.concatenate(list(surfaces.values())))
    return route


class TraceSurface:
    """Clip each foot segment to the ground triangles within one agent climb in Y."""
    def __init__(self,triangles):
        import numpy as np
        import shapely
        # Inverting adjacent float32 faces separately can open a gap on a shared edge.
        triangles = np.asarray(triangles,dtype=float)
        edges = triangles[:,1:]-triangles[:,:1]
        valid = np.abs(np.linalg.det(edges[:,:,::2]))>1e-6
        self.triangles = triangles[valid]
        self.inverse = np.linalg.inv(edges[valid,:,::2])
        self.tree = shapely.STRtree(shapely.polygons(self.triangles[:,:,::2]))

    def gaps(self,points,segments,faces,climb):
        import numpy as np
        # Inside a triangle, both barycentric weights and the height error are affine in t.
        tri = self.triangles[faces]
        ends = np.stack((points[segments],points[segments+1]),axis=1)
        uv = (ends[:,:,::2]-tri[:,:1,::2]) @ self.inverse[faces]
        weights = np.concatenate((1-uv.sum(2,keepdims=True),uv),axis=2)
        dy = ends[:,:,1]-(weights*tri[:,None,:,1]).sum(2)
        margins = np.dstack((weights,climb-dy,climb+dy))
        margins[np.abs(margins)<1e-9] = 0
        start,finish = margins[:,0],margins[:,1]
        delta = finish-start
        cross = -start/np.where(delta==0,1,delta)
        enter = np.where(delta>0,cross,0).max(1).clip(min=0)
        leave = np.where(delta<0,cross,1).min(1).clip(max=1)
        valid = (enter<=leave)&~((delta==0)&(start<0)).any(1)
        index = segments[valid]
        enter,leave = enter[valid],leave[valid]
        covered = np.zeros(len(points),bool)
        covered[index[enter==0]] = True
        covered[index[leave==1]+1] = True
        # Merge overlapping intervals on each segment before measuring uncovered length.
        order = np.lexsort((enter,index))
        left,right = (index+enter)[order],(index+leave)[order]
        previous = np.maximum.accumulate(np.r_[0,right])[:-1]
        spans = np.maximum(0,right-np.maximum(left,previous))
        gaps = 1-np.bincount(index[order],weights=spans,minlength=len(points)-1)
        gaps[gaps<1e-8] = 0
        return ~covered,gaps

    def sample_offsets(self,points,climb):
        """Distinguish a vertical miss over a triangle from a horizontal gap."""
        import numpy as np
        import shapely
        samples = shapely.points(points[:,::2])
        indices,faces = self.tree.query_nearest(samples)
        if not len(indices):
            return {}
        lines = shapely.shortest_line(samples[indices],self.tree.geometries[faces])
        nearest = shapely.get_coordinates(shapely.get_point(lines,-1))
        tri = self.triangles[faces]
        uv = np.einsum('ij,ijk->ik',nearest-tri[:,0,::2],self.inverse[faces])
        y = tri[:,0,1]+(uv*(tri[:,1:,1]-tri[:,:1,1])).sum(1)
        delta = points[indices,1]-y
        valid = np.abs(delta)<=climb+1e-8
        distances = shapely.length(lines)
        if len(np.unique(indices[valid]))==len(points):
            return dict(maxSampleOffsetXZCm=round(float(distances[valid].max()),6))
        # Multiple storeys and shared edges can yield several triangles per sample.
        order = np.argsort(abs(delta))
        _,first = np.unique(indices[order],return_index=True)
        closest = order[first]
        missed = closest[(distances[closest]==0)&~valid[closest]]
        if not len(missed):
            return {}
        worst = missed[np.argmax(abs(delta[missed]))]
        return dict(heightMismatch=dict(samples=len(missed),xyz=points[indices[worst]].round(3).tolist(),
                        surfaceYcm=round(float(y[worst]),3),deltaYcm=round(float(delta[worst]),3)))

    def route_report(self,points,start,end,climb,*,recast=False):
        """Check a simulated route, retaining the strict result even for rounded Detour endpoints."""
        import numpy as np
        import shapely
        def check_route(path):
            track = [(None,None,p,None) for p in route_probes(path)]
            return self.report(track,start,end,climb,recorded=False)
        result = check_route(points)
        if not recast or not len(self.tree) or not (result.get('offSamples') or result.get('offSegments')):
            return result
        # A nearest point on a sloping edge may no longer be on it after float32 storage.
        trial = list(points)
        shifts = {}
        for i,label in ((0,'start'),(-1,'end')):
            x,y,z = points[i]
            pos = shapely.Point(x,z)
            face = self.tree.geometries[self.tree.nearest(pos)]
            line = shapely.shortest_line(pos,face)
            u,v = line.coords[-1]
            if line.length and np.array_equal(np.float32([u,v]).astype(float),[x,z]):
                trial[i] = [u,y,v]
                shifts[label] = round(line.length,6)
        if shifts:
            checked = check_route(trial)
            if 'skipped' not in checked:
                result['endpointRounding'] = dict(shiftXZCm=shifts,offSamples=checked['offSamples'],
                    offSegments=checked['offSegments'],offXZCm=checked['offXZCm'])
        return result

    def report(self,track,start,end,climb,*,recorded=True):
        import numpy as np
        import shapely
        points = np.array([p for _,_,p,_ in track],dtype=float)
        xz = points[:,::2]
        # mesh_index loads two extra 25.6 m tiles on each side of the route.
        bounds = np.array([start,end])[:,::2]
        if (xz.min(0)<bounds.min(0)-5100).any() or (xz.max(0)>bounds.max(0)+5100).any():
            return dict(skipped='outsideTiles')
        low = np.minimum(xz[:-1],xz[1:])-.5
        high = np.maximum(xz[:-1],xz[1:])+.5
        segments,faces = self.tree.query(shapely.box(*low.T,*high.T))
        missing,gaps = self.gaps(points,segments,faces,climb)
        length = np.linalg.norm(np.diff(xz,axis=0),axis=1)
        result = dict(climbCm=climb,offSamples=int(missing.sum()),samples=len(points),
                      offXZCm=round(float(gaps@length),2),offSegments=int(np.count_nonzero(gaps)))
        if not (missing.any() or gaps.any()):
            return result
        if missing.any():
            result.update(self.sample_offsets(points[missing],climb))
        i = int(np.flatnonzero(gaps)[0] if gaps.any() else np.flatnonzero(missing)[0])
        result['first'] = dict(xyz=track[i][2])
        if not recorded:
            result['first']['sample'] = i+1
            return result
        result['first']['ms'] = track[i][1]
        # The recorder rounds to whole centimetres. Try one constant shift for the entire
        # pass, strictly inside each rounding cell. Never change the scored recording.
        for x,z in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            shift = [.49*x,0,.49*z]
            off,uncovered = self.gaps(points+shift,segments,faces,climb)
            if not (off.any() or uncovered.any()):
                result['roundingShiftXZCm'] = shift[::2]
                break
        return result


def detour_deviation(track,route,direction,start,end,projections):
    """Horizontal distance from observed feet to the continuous simulated line."""
    import shapely
    key = 'forward' if direction=='AB' else 'reverse'
    if key+'Error' in route:
        return dict(skipped='unreachable')
    if not route[key+'M']:
        return dict(skipped='collapsed')
    if max(v['distance'] for v in route[key+'OffsetsCm'].values())>65:
        return dict(skipped='offset')
    samples = shapely.points([(x,z) for _,_,(x,y,z),_ in track])
    def deviation(points):
        line = shapely.LineString([p[::2] for p in points])
        distances = shapely.distance(samples,line)
        index = int(distances.argmax())
        _,ms,xyz,_ = track[index]
        return dict(medianXZCm=round(float(statistics.median(distances)),2),
                    maxXZCm=round(float(distances[index]),2),ms=ms,xyz=xyz)
    a,b = [(p[0],p[2]) for p in (start,end)]
    direct = shapely.distance(samples,shapely.LineString([a,b]) if a!=b else shapely.Point(a))
    result = deviation(route[key+'PointsCm'])
    result.update(segment=route.get(key+'Segment'),lengthM=route[key+'M'],
                  directMedianXZCm=round(float(statistics.median(direct)),2),directMaxXZCm=round(float(direct.max()),2))
    if projections.get(0):
        result['projection'] = projections[0]
    angle = route.get(key+'AnyAngle')
    if angle:
        if 'points' in angle:
            alternative = deviation(angle['points'])
            alternative['lengthM'] = angle['lengthM']
            if projections.get('anyAngle'):
                alternative['projection'] = projections['anyAngle']
            result['anyAngle'] = alternative
        else:
            result['anyAngle'] = dict(skipped=angle['skipped'])
    for trial in route.get(key+'Departures',()):
        row = {k:v for k,v in trial.items() if k not in ('points','approach')}
        if 'points' in trial:
            variant = shapely.LineString([p[::2] for p in trial['points']])
            gaps = shapely.distance(samples,variant)
            row.update(xyz=trial['points'][0],medianXZCm=round(float(statistics.median(gaps)),2),
                       maxXZCm=round(float(gaps.max()),2))
            if projections.get(row['shiftCm']):
                row['projection'] = projections[row['shiftCm']]
        result.setdefault('departures',[]).append(row)
    return result


def segment_summary(track,codes):
    """Keep directional disagreements separate from a failure in both directions."""
    counts = dict(clear=0,repeated=0,forwardOnly=0,reverseOnly=0,blocked=0,otherPolygon=0,missing=0,offset=0,unknown=0)
    labels = {'C':'clear','B':'blocked','P':'otherPolygon','M':'missing','O':'offset','?':'unknown','S':'repeated'}
    first = {}
    for i,(forward,reverse) in enumerate(codes):
        if '?' in (forward,reverse):
            kind = 'unknown'
        elif forward==reverse:
            kind = labels[forward]
        elif 'C' in (forward,reverse):
            kind = 'forwardOnly' if forward=='C' else 'reverseOnly'
        else:
            kind = 'otherPolygon'
        counts[kind] += 1
        if kind not in ('clear','repeated') and kind not in first:
            frame,ms,xyz,_ = track[i]
            first[kind] = dict(xyz=xyz,forward=labels[forward],reverse=labels[reverse])
            if ms is None:
                first[kind]['sample'] = i+1
            else:
                first[kind].update(frame=frame,ms=ms,endFrame=track[i+1][0],endMs=track[i+1][1])
    return dict(pairs=len(codes),counts=counts,first=first)


def check_segments(mesh,crossings):
    import navmesh
    import numpy as np
    from adanos_nav import WORLD_ORIGIN
    trials = []
    for report,track in crossings:
        points = np.array([p for _,_,p,_ in track],dtype=float)
        trials.append((report,track,points))
        shift = report['surface'].get('roundingShiftXZCm')
        if shift:
            trials.append((report,track,points+[shift[0],0,shift[1]]))
    try:
        codes = navmesh.trace_segments(mesh,[points/100-WORLD_ORIGIN for _,_,points in trials],cache=True)
    except (NotImplementedError,ValueError) as exc:
        for report,_ in crossings:
            report['segments'] = dict(skipped='unverified' if isinstance(exc,NotImplementedError) else 'failed')
        return
    for (report,track,_),values in zip(trials,codes,strict=True):
        result = segment_summary(track,values)
        if 'segments' in report:
            report['segments']['roundingTrial'] = result
        else:
            report['segments'] = result


def planned_segments(net,gates,start,end,surfaces,mesh,climb):
    """Check only the requested XNAV chain. An unrelated shorter path cannot stand in for it."""
    import numpy as np
    from native_navigation import preview_route
    ground = TraceSurface(np.concatenate(list(surfaces.values())))
    rows,crossings = [],[]
    for key,a,b,order in [('forward',start,end,gates),('reverse',end,start,gates[::-1])]:
        for clearance in (0,35):
            route = preview_route(net,a,b,True,clearance=clearance)
            row = dict(direction=key,clearanceCm=clearance)
            rows.append(row)
            if 'error' in route or route['blockedEnds'] or any(route['gaps']):
                row['skipped'] = 'unreachable'
                if route.get('blockedDetails'):
                    row['blockedDetails'] = route['blockedDetails']
            elif route['pathIds']!=[identifier for kind,identifier in order if kind=='path']:
                row['skipped'] = 'otherPath'
            elif route['lengthM']>1000 or len(route['points'])>10000:
                row['skipped'] = 'length'
            else:
                track = [(None,None,p,None) for p in route_probes(route['points'])]
                if len(track)<2:
                    row['skipped'] = 'unreachable'
                    continue
                row.update(lengthM=route['lengthM'],ordered=len(checkpoints(track,net,order)),
                           surface=ground.report(track,a,b,climb,recorded=False))
                if not row['surface'].get('skipped'):
                    crossings.append((row,track))
    if crossings:
        check_segments(mesh,crossings)
    return rows


def analyze(rows,start,end,net=None,gates=(),*,actor=None,obstacle=None,obstacle_id=None,instances=None,detour=None):
    distance = math.dist(point(start),point(end))
    check(distance>=100,'Trace endpoints must be at least 1 m apart.')
    check(actor is None or (type(actor)==int and 0<actor<=100000),'Invalid NPC actor ID.')
    obstacle_id,obstacle,shape = resolve_obstacle(net,obstacle,obstacle_id)
    tolerance = endpoint_radius(distance)
    tracks,passes,nearest = {},[],{}
    crossings = []
    projections = {}
    first_arrival = None
    actors = set()
    count = 0
    interruptions = dict(missingFrame=0,timeGap=0,jump=0)
    pending,round_trips = {},[]
    classic_id=None
    states=[]
    last_state=last_sample=project_rows=None
    for frame,ms,uid,xyz,*extra in rows:
        if actor is not None and actor!=uid:
            continue
        count += 1
        actors.add(uid)
        refs=extra[0] if extra else None
        if refs:
            check(detour is None,'Detour comparison requires an Adanos recording.')
            classic_id=refs['actorId']
            if 'routine' in refs:
                state=refs['routine']
                if not states and instances and classic_id.endswith('00000000'):
                    key=str(uuid.UUID(bytes_le=bytes.fromhex(classic_id[:32])))
                    project_rows=instances.get(key,{}).get('routines',{}).get('rows')
                gap=last_sample is not None and (frame!=last_sample[0]+1 or ms-last_sample[1]>350)
                if gap or state!=last_state:
                    entry=dict(state,startMs=ms,xyz=xyz,gapBefore=gap)
                    if project_rows:
                        entry['project']=routine_match(state,project_rows)
                    states.append(entry)
                    last_state=state
                states[-1]['endMs']=ms
                last_sample=frame,ms
        sample=frame,ms,xyz,refs
        side = None
        endpoints = [('A',start,math.dist(xyz,start)),('B',end,math.dist(xyz,end))]
        for name,p,gap in endpoints:
            if gap<=tolerance:
                side = name
                if first_arrival is None:
                    other = 'B' if name=='A' else 'A'
                    first_arrival = dict(endpoint=name,ms=ms,other=other)
                    if other in nearest:
                        previous = nearest[other]
                        first_arrival['closestBefore'] = dict(previous,distanceCm=round(previous['distanceCm'],2))
        for name,p,gap in endpoints:
            if name not in nearest or gap<nearest[name]['distanceCm']:
                nearest[name] = dict(actor=uid,ms=ms,xyz=xyz,distanceCm=gap,dyCm=xyz[1]-p[1])
        if uid in tracks:
            origin,track = tracks[uid]
            n,t,p,_ = track[-1]
            # Missing poses, long pauses and implausible jumps split an observation.
            reason = None
            if frame!=n+1:
                reason = 'missingFrame'
            elif not 0<ms-t<=350:
                reason = 'timeGap'
            elif math.dist(p,xyz)>min(100,ms-t):
                reason = 'jump'
            if reason:
                interruptions[reason] += 1
                del tracks[uid]
                pending.pop(uid,None)
            elif side!=origin:
                track.append(sample)
                if side:
                    ordered=gates if origin=='A' else gates[::-1]
                    hits = checkpoints(track,net,ordered)
                    points = [row[2] for row in track]
                    result = dict(actor=uid,direction=origin+side,startMs=track[0][1],endMs=ms,
                                  samples=len(track),lengthM=round(sum(math.dist(p,q) for p,q in zip(points,points[1:]))/100,3),
                                  checkpoints=hits,allCheckpoints=len(hits)==len(gates) if gates else None)
                    if detour is not None:
                        if origin not in projections:
                            key = 'forward' if origin=='A' else 'reverse'
                            projections[origin] = departure_projections(detour,key,net,ordered)
                        result['detour'] = detour_deviation(track,detour,origin+side,start,end,projections[origin])
                        if 'surface' in detour:
                            surface = detour['surface'].report(track,start,end,detour['agentClimbCm'])
                            result['detour']['surface'] = surface
                            if not surface.get('skipped') and 'traceMesh' in detour:
                                crossings.append((result['detour'],track))
                    if gates:
                        extra = []
                        result['missedCheckpoints'] = missed_gates(ordered,hits,lambda gate: checkpoints(track,net,[gate]),extra)
                        if result['missedCheckpoints']:
                            result['nearestMisses'] = list(nearest_missed_samples(track,net,ordered,result['missedCheckpoints']))
                        if extra:
                            result['unsequencedCheckpoints'] = extra
                    if refs and gates:
                        matched=checkpoints(track,net,ordered,require_reference=True)
                        result.update(cpCheckpoints=matched,allCpReferences=len(matched)==len(ordered))
                    if obstacle:
                        result['obstacle'] = obstacle_check(points,obstacle,shape)
                        if refs:
                            # The first value may predate the trip. Keep it separate from changes.
                            values=[r['lastObstacle'] for _,_,_,r in track]
                            result['obstacle'].update(initialId=values[0],changes=[
                                dict(ms=track[i][1],xyz=track[i][2],id=value)
                                for i,value in enumerate(values) if i and value!=values[i-1]])
                            if obstacle_id:
                                changes = result['obstacle']['changes']
                                result['obstacle']['targetStatus'] = (
                                    'changedToTarget' if any(c['id']==obstacle_id for c in changes)
                                    else 'atDeparture' if values[0]==obstacle_id else 'absent')
                    check(len(passes)<1000,'Too many crossings. Select one actor or a shorter recording.')
                    passes.append(result)
                    # A stop at an endpoint is allowed. Only pair uninterrupted legs of one actor.
                    first = pending.pop(uid,None)
                    if first is None:
                        pending[uid] = result
                    else:
                        pair = dict(actor=uid,direction=first['direction']+side,
                                    startMs=first['startMs'],endMs=ms,
                                    allCheckpoints=first['allCheckpoints'] and result['allCheckpoints'])
                        if 'allCpReferences' in first:
                            pair['allCpReferences'] = first['allCpReferences'] and result['allCpReferences']
                        round_trips.append(pair)
        if side:
            tracks[uid] = side,[sample]
    check(count,'No matching NPC observations.')
    if crossings:
        check_segments(detour['traceMesh'],crossings)
    for near in nearest.values():
        near['distanceCm'] = round(near['distanceCm'],2)
    return dict(start=start,end=end,radiusCm=tolerance,samples=count,breaks=sum(interruptions.values()),
                firstArrival=first_arrival if len(actors)==1 else None,
                breakReasons=interruptions,passes=passes,roundTrips=round_trips,nearest=nearest,
                classicActorId=classic_id,cpRoutines=states,onlyActor=next(iter(actors)) if len(actors)==1 else None,
                expected=gates,obstacle=obstacle,obstacleId=obstacle_id,evidence='sampledPositions',routeVerified=False,
                installationVerified=False)


def recording(file,*route,actor=None,obstacle=None,obstacle_id=None,before=None,before_actor=None,instances=None,
              actor_name=None,detour=None):
    """Compare two independent captures against exactly the same geometry."""
    check(before is not None or before_actor is None,'Select a control recording first.')
    identity = {}
    if detour is not None:
        identity['detourMesh'] = detour['mesh']
        identity['equivalentMeshes'] = detour.get('equivalentMeshes',[])
    if actor_name is not None:
        check(actor is None and before_actor is None,'Choose --actor-name or numeric session IDs.')
        ticks,identity['actorLog'] = named_actor(file,actor_name)
        actor = identity['actorLog']['actor']
        if before is not None:
            control_ticks,identity['beforeActorLog'] = named_actor(before,actor_name)
            check(not ticks.samefile(control_ticks),'Keep each recording with its own sim-ticks.tsv in a separate folder.')
            before_actor = identity['beforeActorLog']['actor']
    options = dict(obstacle=obstacle,obstacle_id=obstacle_id,instances=instances)
    if before is None:
        return {**analyze(samples(file),*route,actor=actor,detour=detour,**options),**identity}

    def read(data):
        if isinstance(data,bytes):
            return data
        check(Path(data).stat().st_size<=34*1024**2,'Oversized NPC trace.')
        return Path(data).read_bytes()

    first,second = read(before),read(file)
    check(first!=second,'Select two different NPC recordings.')
    old = analyze(samples(first),*route,actor=before_actor,**options)
    new = analyze(samples(second),*route,actor=actor,detour=detour,**options)
    obstacle = new['obstacle']
    check(old['classicActorId']==new['classicActorId'],'Use the same engine and the same CP actor in both recordings.')
    check(old['onlyActor'] and new['onlyActor'],'Select one NPC ID in each recording with multiple actors.')

    def counts(report,direction):
        trips = [p for p in report['passes'] if p['direction']==direction]
        result = dict(crossings=len(trips))
        if report['expected']:
            result['geometry'] = sum(p['allCheckpoints'] for p in trips)
            if report['classicActorId']:
                result['references'] = sum(p['allCpReferences'] for p in trips)
        if obstacle:
            result['detours'] = sum(p['obstacle']['around'] for p in trips)
            if trips and 'collisionBox' in trips[0]['obstacle']:
                result['boxCrossings'] = sum(p['obstacle']['collisionBox']['insideCm']>0 for p in trips)
            if obstacle_id and report['classicActorId']:
                result['targetChanges'] = sum(p['obstacle']['targetStatus']=='changedToTarget' for p in trips)
        return result

    directions = {d:dict(before=counts(old,d),after=counts(new,d)) for d in ('AB','BA')}
    if obstacle:
        # A bent control walk can cross the footprint even when the straight A–B segment misses it.
        for direction,row in directions.items():
            prior,current = [[p['obstacle'] for p in r['passes'] if p['direction']==direction] for r in (old,new)]
            if not prior or not current or not all(o['nearLevel'] for o in prior+current):
                continue
            previous = max(o['traceCm'] for o in prior)
            present = min(o['traceCm'] for o in current)
            # Require all old walks inside and all new walks clear, allowing for rounded TSV coordinates.
            row['outline'] = dict(beforeMaxCm=previous,afterMinCm=present,
                                  crossedThenClear=previous < -1 and present > 1)
            if all('collisionBox' in o for o in prior+current):
                inside = min(o['collisionBox']['insideCm'] for o in prior)
                gap = min(o['collisionBox']['clearanceXZCm'] for o in current)
                row['box'] = dict(beforeMinInsideCm=inside,afterMinClearanceXZCm=gap,
                                  crossedThenClear=inside>1 and gap>1)
    new['comparison'] = dict(beforeActor=old['onlyActor'],afterActor=new['onlyActor'],
                             sameClassicId=bool(new['classicActorId']),directions=directions,
                             beforeRoundTrips=old['roundTrips'],beforeBreakReasons=old['breakReasons'],
                             beforeCpRoutines=old['cpRoutines'],
                             beforeBreaks=old['breaks'],beforeSamples=old['samples'])
    new.update(identity)
    return new
