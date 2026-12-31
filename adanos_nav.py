"""Opt-in, reversible handoff to the engine. Studio never writes Adanos navmesh data."""
from datetime import datetime
import hashlib
import math
import mmap
import os
from pathlib import Path
import re
import struct
import subprocess

from formats import check

CACHE_FILE = re.compile(r'(navmesh|reach)-[0-9a-f]{32}\.bin', re.I)
WORLD_ORIGIN = (910,53,-115)  # Adanos local coordinates in metres (Adanos-Core/LocatorWorld.h).


def shared_folder(engine):
    readme = engine/'README.txt'
    if readme.is_file() and '%localappdata%\\adanos' in readme.read_text('utf-8',errors='replace').lower():
        check(os.environ.get('LOCALAPPDATA'),'Missing LOCALAPPDATA.')
        return Path(os.environ['LOCALAPPDATA'])/'Adanos/NavmeshCache'


def paths(game, folder=''):
    folder = Path(folder or os.environ.get('BELIAR_ADANOS_DIR', game/'Adanos')).resolve()
    check((folder/'adanos.exe').is_file(), 'Set BELIAR_ADANOS_DIR to the folder containing adanos.exe.')
    shared = shared_folder(folder)
    if shared:
        return shared,None
    root = folder/'cache'
    check(root.is_dir() and root.resolve() == root, 'Adanos cache unavailable. Start and close the engine first.')
    active = root/'navmesh'
    backup = root/'navmesh.beliar-backup'
    for path in (active, backup):
        check(path.resolve() == path and (not path.exists() or path.is_dir()), 'Unexpected cache directory.')
    return active, backup


def inventory(folder):
    files = []
    for path in sorted(folder.glob('*')):
        check(path.is_file() and path.resolve() == path and CACHE_FILE.fullmatch(path.name),
              'Unrecognized cache layout. No changes were made.')
        stat = path.stat()
        files.append([path.name, stat.st_size, stat.st_mtime_ns//1000000])
    return files


def local(point):
    return tuple(value/100-offset for value,offset in zip(point,WORLD_ORIGIN))


def target_tiles(points,ox,oz,width):
    """Include every tile touching a brush disk, also across the grid origin."""
    cells = set()
    for point in points:
        x,_,z = local(point[:3])
        r = point[3]/100 if len(point)==4 else 0
        check(0<=r<=30,'Invalid cache probe radius.')
        x,z = x-ox,z-oz
        for i in range(math.floor((x-r)/width),math.floor((x+r)/width)+1):
            for j in range(math.floor((z-r)/width),math.floor((z+r)/width)+1):
                dx = max(0,i*width-x,x-(i+1)*width)
                dz = max(0,j*width-z,z-(j+1)*width)
                if math.hypot(dx,dz)<=r:
                    cells.add((i,j))
    return cells


def mesh_index(path,points=(),route=False,surfaces=None,records=None):
    """Scan v5 records read-only. Count ground polygons like viewer.log, excluding special links."""
    with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        check(236<=len(data)<=256*1024*1024 and data[:12]==b'G3NAVMSH\x05\0\0\0','Invalid mesh.')
        ox,oy,oz,w,h,limit,polys,count = struct.unpack_from('<5f3I',data,100)
        check(all(abs(x)<10000 for x in (ox,oy,oz)) and abs(w-25.6)<.001 and h==w
              and 0<count<=limit<=131072 and 0<polys<=2**20,'Invalid mesh grid.')
        cells = target_tiles(points,ox,oz,w)
        if route:
            xs,zs = zip(*cells)
            cells = {(x,z) for x in range(min(xs)-2,max(xs)+3) for z in range(min(zs)-2,max(zs)+3)}
        offset,total = 132,0
        selected,hashes = [],{}
        for i in range(count):
            size,magic,version,x,z,layer = struct.unpack_from('<I4sIiii',data,offset)
            end = offset+4+size
            check(magic==b'VAND' and version==7 and 100<=size<=4194304 and end<=len(data),'Invalid Detour tile.')
            n,v,links,d,dv,dt,bv,off,ground = struct.unpack_from('<9I',data,offset+28)
            check(0<ground==d and n==ground+off and n<=polys and
                  100+12*(v+dv)+32*n+16*links+12*d+4*dt+16*bv+36*off==size,'Invalid tile counts.')
            profile = tuple(round(v,2) for v in struct.unpack_from('<3f',data,offset+64))
            if not i:
                agent = profile
            check(profile==agent,'Inconsistent agent sizes.')
            total += ground
            if records is not None:
                key = f'{x},{z},{layer}'
                check(key not in records,'Duplicate Detour tile.')
                records[key] = (offset+4,size,hashlib.sha256(data[offset+4:end]).digest())
            if (x,z) in cells:
                tile = data[offset:end]
                key = f'{x},{z},{layer}'
                if surfaces is not None:
                    check(key not in surfaces,'Duplicate Detour tile.')
                    surfaces[key] = ground_triangles(tile[4:],walkable=route)
                if route:
                    selected.append(tile)
                else:
                    check(key not in hashes,'Duplicate Detour tile.')
                    hashes[key] = hashlib.sha256(tile).hexdigest()
            offset = end
        check(offset==len(data),'Unexpected cache tail.')
    if route:
        check(selected and agent==(1.9,.35,.65),'Brak kafli NPC w pobliżu A i B.')
        return struct.pack('<3fi',ox,oy,oz,len(selected))+b''.join(selected)
    return dict(name=path.name,tiles=count,gridCapacity=limit,polygons=total,agent=agent,hashes=hashes,
                grid=[ox,oy,oz,w,h],sampledCells=len(cells))


def read_session(folder,game,log_name,details=False):
    # Only the local CLI passes Path objects for --output capture directories.
    external = isinstance(log_name,Path) and log_name.is_absolute()
    filename = log_name.name if external else str(log_name)
    check(re.fullmatch(r'viewer(?:-\d+)?\.log',filename),'Invalid Adanos log name.')
    log = log_name if external else folder.parent/'Logs'/filename
    if not log.is_file():
        return None,'Brak dziennika. Wybierz istniejący plik viewer.log.'
    with log.open('rb') as f:
        text = f.read(16*1024*1024).decode('utf-8','replace')
        if f.read(1):
            return None,'Dziennik przekracza 16 MiB. Wybierz krótszą sesję.'
    starts = list(re.finditer(r'^Starting Adanos ([^\r\n]+)',text,re.M))
    version = starts[-1][1] if starts else None
    if starts:
        text = text[starts[-1].end():]
    roots = list(re.finditer(r'^Game: (.+?)(?: \((?:--[^\r\n]*|the folder of adanos\.exe)\))?\r?$',text,re.M))
    if not roots:
        return None,'Brak ścieżki gry w ostatniej sesji. Wybierz dziennik z wczytanym światem.'
    if Path(roots[-1][1])!=game:
        return None,'Dziennik dotyczy innej instalacji. Sprawdź profil gry. · '+roots[-1][1]
    caches = re.findall(r'^Package: .*?; logs and caches in ([^\r\n]+)',text[:roots[-1].start()],re.M)
    text = text[roots[-1].end():]
    runs = re.findall(r'^NPC navigation: (\d+) polygons in (\d+) tiles \(([^,\r\n)]+)',text,re.M)
    problems = []
    if not runs:
        problems.append('Brak wyniku nawigacji NPC. Wybierz sesję, w której zakończono wczytywanie świata.')
    if caches and Path(caches[-1])!=folder.parent:
        problems.extend(['Inny katalog pamięci. Sprawdź LOCALAPPDATA dla tej sesji.',caches[-1]])
    if problems:
        return None,' · '.join(problems)
    n,t,mode = runs[-1]
    if mode not in ('built','cache'):
        return None,'Nieznany tryb nawigacji NPC. Sprawdź wersję Adanosa. · '+mode
    info = dict(polygons=int(n),tiles=int(t),mode=mode,logTime=log.stat().st_mtime_ns//1000000)
    if details:
        zones = re.findall(r'^Areas: (\d+) navigation zones\b',text,re.M)
        dialogue = re.findall(r'^Dialogue: (\d+) infos, (\d+) quests, (\d+) strings\b',text,re.M)
        if zones:
            info['navigationZones'] = int(zones[-1])
        if dialogue:
            infos,quests,strings = map(int,dialogue[-1])
            info['dialogue'] = dict(infos=infos,quests=quests,strings=strings)
        daylight = re.findall(r'^Daylight reach: (\d+) blocks [^\r\n]*? (from the cache|from \d+ triangles)',text,re.M)
        if daylight:
            count,source = daylight[-1]
            info['daylight'] = dict(blocks=int(count),mode='cache' if source=='from the cache' else 'built')
        info.update(log=str(log_name),version=version,finished=bool(re.search(r'^Finished successfully\r?$',text,re.M)),
                    cachePath=str(folder) if caches else None,
                    layers=re.findall(r'^Mod layer mounted: ([^\r\n]+)',text,re.M))
    return info,None


def last_session(folder,game,log_name='viewer.log',details=False):
    return read_session(folder,game,log_name,details)[0]


def same_mesh_data(folder,candidates):
    """Only for route simulation. The v5 prefix and per-file key were validated by verify."""
    first = None
    for candidate in candidates:
        digest = hashlib.sha256()
        with (folder/candidate['name']).open('rb') as stream:
            stream.seek(12+64)
            for block in iter(lambda:stream.read(1024*1024),b''):
                digest.update(block)
        if first is not None and digest.digest()!=first:
            return False
        first = digest.digest()
    return True


def verify(folder,game=None,points=(),baseline=None,log_name='viewer.log',details=False,*,for_route=False):
    """A shared cache can contain several unrelated versions of the same world."""
    counts = dict(meshFiles=0,reachFiles=0)
    errors = []
    session,issue = read_session(folder,game,log_name,details) if game else (None,None)
    candidates = []
    for name,size,_ in inventory(folder):
        mesh = name.lower().startswith('navmesh-')
        prefix = b'G3NAVMSH\x05\0\0\0' if mesh else b'adanos-reach-3\n'
        with (folder/name).open('rb') as stream:
            header = stream.read(len(prefix)+64)
        key = header[len(prefix):]
        if (not header.startswith(prefix) or not re.fullmatch(b'[0-9a-f]{64}',key)
                or not name.lower().endswith(key[:32].decode()+'.bin') or size<=len(header)):
            errors.append(name)
        else:
            if game and mesh:
                try:
                    entry = mesh_index(folder/name,points)
                except (ValueError,struct.error,OSError,OverflowError):
                    errors.append(name)
                    continue
                # Adanos 1.3.1 logs the whole grid on a build, occupied tiles on a cache hit.
                field = 'gridCapacity' if session and session['mode']=='built' else 'tiles'
                if (session and entry['agent']==(1.9,.35,.65) and entry[field]==session['tiles']
                        and entry['polygons']==session['polygons']):
                    candidates.append(entry)
            counts['meshFiles' if mesh else 'reachFiles'] += 1
    result = dict(**counts,errors=errors,ready=bool(counts['meshFiles'] and not errors))
    if game:
        match = candidates[0] if len(candidates)==1 else None
        if errors:
            issue = 'Nie można odczytać pamięci. Sprawdź pliki BIN. · '+', '.join(errors)
        elif len(candidates)>1 and for_route and same_mesh_data(folder,candidates):
            match = candidates[0]
            result['equivalentMeshes'] = [item['name'] for item in candidates]
        elif len(candidates)>1:
            issue = 'Pasuje kilka siatek NPC. Wybierz sesję z jednoznacznym wynikiem. · '+str(len(candidates))
        elif session and not match:
            issue = 'Brak pasującej siatki NPC. Sprawdź pliki BIN tej sesji.'
        if issue:
            result['issue'] = issue
        result.update(shared=True,ready=bool(match and not errors),session=session,match=match)
        if baseline is not None:
            previous = baseline.get('match')
            new_log = bool(session and session['logTime']>baseline.get('logTime',0))
            result.update(logUpdated=new_log,changedTiles=None,newFile=False)
            if new_log and match:
                result['newFile'] = not any(name==match['name'] for name,size,time in baseline['files'])
                if (previous and previous.get('grid')==match['grid']
                        and match['sampledCells'] and (previous['hashes'] or match['hashes'])):
                    a,b = previous['hashes'],match['hashes']
                    result['changedTiles'] = sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))
    return result


def ground_triangles(tile,*,walkable=False):
    """Decode Detour detail triangles in game centimetres, excluding off-mesh links."""
    import numpy as np
    n,v,links,d,dv,dt = struct.unpack_from('<6I',tile,24)
    poly = 100+12*v
    detail = poly+32*n+16*links
    extra = detail+12*d
    indices = extra+12*dv
    check(0<d<=n and indices+4*dt<=len(tile),'Invalid surface sections.')
    vertices = np.frombuffer(tile,'<f4',v*3,100).reshape(-1,3)
    interior = np.frombuffer(tile,'<f4',dv*3,extra).reshape(-1,3)
    faces = np.frombuffer(tile,'u1',dt*4,indices).reshape(-1,4)
    result = []
    disabled = 0
    for i in range(d):
        size = tile[poly+32*i+30]
        start,first,count,length = struct.unpack_from('<IIBB',tile,detail+12*i)
        check(3<=size<=6 and start+count<=dv and length>0 and first+length<=dt,'Invalid surface polygon.')
        ids = np.frombuffer(tile,'<u2',size,poly+32*i+4)
        corners = faces[first:first+length,:3]
        check(ids.max()<v and corners.max()<size+count,'Invalid surface corner.')
        if walkable and not struct.unpack_from('<H',tile,poly+32*i+28)[0]:
            disabled += length
            continue
        points = np.concatenate((vertices[ids],interior[start:start+count]))
        result.append(points[corners])
    xyz = np.concatenate(result) if result else np.empty((0,3,3))
    check(len(xyz)+disabled==dt and np.isfinite(xyz).all(),'Invalid surface triangles.')
    return (xyz+WORLD_ORIGIN)*100


def surface_signature(triangles):
    # Ignore triangle order, winding, neighbour references and off-mesh links.
    return sorted(tuple(sorted(p.tobytes() for p in tri)) for tri in triangles)


def compare_all_tiles(first,second):
    """Compare every record, decoding only changed tiles and keeping one pair in memory."""
    def surface(stream,record):
        offset,size,digest = record
        stream.seek(offset)
        raw = stream.read(size)
        check(hashlib.sha256(raw).digest()==digest,'Cache changed during comparison.')
        return surface_signature(ground_triangles(raw))

    (old_path,old),(new_path,new) = first,second
    geometry,other = [],[]
    with old_path.open('rb') as a,new_path.open('rb') as b:
        for key in sorted(old.keys() | new.keys()):
            if key not in old or key not in new:
                geometry.append(key)
            elif old[key][2]!=new[key][2]:
                if surface(a,old[key])==surface(b,new[key]):
                    other.append(key)
                else:
                    geometry.append(key)
    return dict(compared=len(old.keys() | new.keys()),changedSurfaceTiles=geometry,otherChangedTiles=other)


def daylight_blocks(folder,session,selected=None):
    """Adanos reach v3 stores 512 bytes per block, in no stable record order."""
    count = session.get('daylight',{}).get('blocks',0)
    check(0<count<=200000,'Missing or unsupported daylight block count. · '+session['log'])
    candidates = [folder/name for name,size,_ in inventory(folder)
                  if name.lower().startswith('reach-') and size==128+524*count]
    if selected is not None:
        candidates = [p for p in candidates if p.name.lower()==selected.lower()]
    check(len(candidates)==1,f"Daylight reach · {session['log']} · {count} blocks · "
          f"{len(candidates)} matching files. Check --before-reach or --after-reach, "
          "or omit --daylight to compare navigation only.")
    path = candidates[0]
    blocks = {}
    with path.open('rb') as stream:
        header = stream.read(128)
        check(len(header)==128 and re.fullmatch(b'adanos-reach-3\n[0-9a-f]{64}\n',header[:80])
              and path.stem.lower()=='reach-'+header[15:47].decode()
              and struct.unpack_from('<Q',header,120)[0]==count,'Invalid daylight cache header.')
        for _ in range(count):
            record = stream.read(524)
            check(len(record)==524,'Truncated daylight block.')
            key = struct.unpack_from('<iii',record)
            check(key not in blocks,'Duplicate daylight block.')
            blocks[key] = hashlib.sha256(record[12:]).digest()
        check(not stream.read(1),'Unexpected daylight data.')
    return path.name,header[80:120],blocks


def compare_daylight(first,second,*,before_reach=None,after_reach=None):
    a,layout,old = daylight_blocks(*first,selected=before_reach)
    b,other,new = daylight_blocks(*second,selected=after_reach)
    check(layout==other,'Daylight grid parameters differ.')
    changed = sorted(k for k in old.keys() & new.keys() if old[k]!=new[k])
    added,removed = sorted(new.keys()-old.keys()),sorted(old.keys()-new.keys())
    return dict(before=a,after=b,changed=len(changed),added=len(added),removed=len(removed),
                selectedByName=dict(before=before_reach is not None,after=after_reach is not None),
                examples=dict(changed=changed[:10],added=added[:10],removed=removed[:10]))


def cache_folder(path,default):
    if path is None:
        return default
    check(path.is_absolute() and path.name.lower()=='navmeshcache' and path.is_dir(),
          'Specify an absolute path to the session’s NavmeshCache directory.')
    return path.resolve()


def compare_logs(game,engine,actions,before,after,start=None,end=None,*,before_cache=None,after_cache=None,
                 all_tiles=False,daylight=False,before_game=None,before_reach=None,after_reach=None):
    """Compare two logged human meshes over a project's terrain footprint, read-only."""
    from native_navigation import surface_at
    default,backup = paths(game,engine)
    first,second = cache_folder(before_cache,default),cache_folder(after_cache,default)
    check(backup is None and (before!=after or first!=second),'Wybierz dwa różne dzienniki Adanosa.')
    points = terrain_targets(actions)
    check(points,'Projekt nie zawiera zmian terenu.')
    if start is not None or end is not None:
        validate_route(start,end)
    def read(name,folder,explicit,root):
        info = verify(folder,root,points,log_name=name,details=True)
        check(info['ready'],str(name)+' · '+info.get('issue',''))
        meta = info['session']
        check(not explicit or meta['cachePath'],'The log does not identify its cache directory.')
        layers = meta.pop('layers')
        surfaces = {}
        match = info['match']
        path = folder/match['name']
        records = {} if all_tiles else None
        index = mesh_index(path,points,surfaces=surfaces,records=records)
        check(index==match,'Cache changed during comparison.')
        meta.update(game=str(root),mesh=index['name'],sampled=index['sampledCells'],covered=len(surfaces),
                    storedTiles=index['tiles'],gridCapacity=index['gridCapacity'])
        if start is not None:
            try:
                meta['route'] = route_on_mesh(folder/index['name'],start,end)
            except ValueError as exc:
                meta['routeError'] = str(exc)
        return meta,layers,index,surfaces,(path,records)
    old,layers1,index1,base,records1 = read(before,first,before_cache is not None,before_game or game)
    new,layers2,index2,current,records2 = read(after,second,after_cache is not None,game)
    check(old['logTime']<new['logTime'],'Wybierz najpierw starszy dziennik.')
    check(old['version']==new['version'] and old['version'],'Wersje Adanosa są różne lub nieznane.')
    check(index1['grid']==index2['grid'] and (base or current),'Brak porównywalnej siatki w obszarze zmian.')
    changed = []
    for key in sorted(base.keys() | current.keys()):
        if index1['hashes'].get(key)==index2['hashes'].get(key):
            continue
        if key not in base or key not in current or surface_signature(base[key])!=surface_signature(current[key]):
            changed.append(key)
    ox,_,oz,width,_ = index1['grid']
    probes = []
    centers = sorted(set(tuple(p[:3]) for p in points))
    stride = math.ceil(len(centers)/256)
    sample = centers[::stride]
    comparable = before_only = after_only = 0
    for point in sample:
        x,y,z = point
        i,j = next(iter(target_tiles([point],ox,oz,width)))
        def height(tiles):
            values = [surface_at(tris,x,y,z,500) for key,tris in tiles.items() if key.startswith(f'{i},{j},')]
            levels = [v for v in values if v is not None]
            return round(min(levels,key=lambda v:abs(v-y)),2) if levels else None
        a,b = height(base),height(current)
        if a is None or b is None:
            before_only += a is not None
            after_only += b is not None
            continue
        comparable += 1
        if abs(b-a)<1:
            continue
        probes.append(dict(point=point,beforeY=a,afterY=b,deltaCm=round(b-a,2)))
    probes.sort(key=lambda p:abs(p['deltaCm']),reverse=True)
    same_cache = first==second if old.get('cachePath') and new.get('cachePath') else None
    result = dict(before=old,after=new,sameCache=same_cache,addedLayers=[v for v in layers2 if v not in layers1],
                removedLayers=[v for v in layers1 if v not in layers2],
                commonOrderPreserved=[v for v in layers1 if v in layers2]==[v for v in layers2 if v in layers1],
                changedSurfaceTiles=changed,centers=len(centers),tested=len(sample),comparable=comparable,
                beforeOnly=before_only,afterOnly=after_only,heightChanges=len(probes),examples=probes[:10])
    if all_tiles:
        result['wholeMesh'] = compare_all_tiles(records1,records2)
    if daylight:
        result['daylight'] = compare_daylight((first,old),(second,new),
                                              before_reach=before_reach,after_reach=after_reach)
    return result


def validate_route(start,end):
    import navmesh
    check(navmesh.vector(start) and navmesh.vector(end) and 1<=math.dist(start,end)<=20000,
          'Wybierz dwa różne punkty w odległości do 200 m.')


def inspect_cache(game,engine,log_name=None,cache_dir=None,*,route=False):
    default,backup = paths(game,engine)
    if backup is not None:
        check(not route,'Sprawdzanie trasy wymaga wspólnej pamięci Adanosa w formacie v5.')
        check(not log_name and not cache_dir,'Session logs require the shared Adanos cache.')
    folder = cache_folder(cache_dir,default)
    info = verify(folder,game if backup is None else None,log_name=log_name or 'viewer.log',details=True,for_route=route)
    if cache_dir and info.get('session'):
        check(info['session']['cachePath'],'The log does not identify its cache directory.')
    return dict(path=str(folder),**info)


def cached_landings(path,landings):
    """Measure generated octagons on the session mesh, including neighbouring tiles."""
    import numpy as np
    from native_navigation import landing_clearance
    surfaces = {}
    centers = [np.mean(points,axis=0).tolist() for _,_,points in landings]
    probes = [[*p,420] for p in centers]
    info = mesh_index(path,probes,surfaces=surfaces)
    ox,_,oz,width,_ = info['grid']
    results = []
    for (number,identifier,points),center,probe in zip(landings,centers,probes):
        cells = target_tiles([probe],ox,oz,width)
        local = [tri for key,tri in surfaces.items() if tuple(map(int,key.split(',')[:2])) in cells]
        row = dict(link=number,zone=identifier)
        if local:
            row.update(landing_clearance(np.concatenate(local),center,points))
        else:
            row['skipped'] = 'noTiles'
        results.append(row)
    return results


def check_route(game,engine,start,end,log_name='viewer.log',cache_dir=None,*,landings=(),departures=False,surfaces=None):
    validate_route(start,end)
    info = inspect_cache(game,engine,log_name,cache_dir,route=True)
    check(info['ready'],str(log_name)+' · '+info.get('issue',''))
    path = Path(info['path'])/info['match']['name']
    result = dict(mesh=path.name,session=info['session'],equivalentMeshes=info.get('equivalentMeshes',[]),
                  agentClimbCm=round(100*info['match']['agent'][2],2),
                  **route_on_mesh(path,start,end,departures=departures,surfaces=surfaces))
    if landings:
        result['landings'] = cached_landings(path,landings)
    return result


def check_chain(studio,index,log_name='viewer.log',cache_dir=None,*,start=None,end=None,obstacle=None,obstacle_id=None):
    """Compare a logged Detour mesh with the planned XNAV corridors, without an NPC recording."""
    from npc_trace import compare_projection,planned_chain,resolve_obstacle,obstacle_check,route_probes
    plan,net,gates = planned_chain(studio,index)
    if start is None and end is None:
        start,end = plan['start'],plan['end']
    else:
        validate_route(start,end)
    custom = start!=plan['start'] or end!=plan['end']
    obstacle_id,obstacle,shape = resolve_obstacle(net,obstacle,obstacle_id)
    landings = [(i,key,net.zones[bytes.fromhex(key[:32])]) for i,key in plan.get('landingLinks',())]
    surfaces = {}
    result = check_route(studio.catalog.game,studio.adanos,start,end,log_name,cache_dir,landings=landings,surfaces=surfaces)
    mesh = result.pop('traceMesh',None)
    if surfaces and mesh:
        from npc_trace import planned_segments
        result['plannedSegments'] = planned_segments(net,gates,start,end,surfaces,mesh,result['agentClimbCm'])
    if obstacle_id:
        key = bytes.fromhex(obstacle_id[:32])
        bounds = net.object_heights(key,net.circle_data()[0][key][4])
        if bounds:
            result['obstacleHeightCm'] = round(bounds[1]-bounds[0],2)
    comparison = {}
    for key,ordered in [('forward',gates),('reverse',gates[::-1])]:
        if key+'Error' in result:
            continue
        route = plan['withCircles'][key]
        offsets = [v['distance'] for v in result[key+'OffsetsCm'].values()]
        distance = result[key+'M']
        points = result[key+'PointsCm']
        row = comparison[key] = compare_projection(points,net,ordered,offsets,distance)
        if 'skipped' in row:
            continue
        if obstacle:
            row['obstacle'] = obstacle_check(list(route_probes(points)),obstacle,shape)
        if not custom and route.get('usesPlan') and not route['blockedEnds'] and not any(route['gaps']):
            row['plannedM'] = route['lengthM']
            # Compare lengths only when the difference exceeds both endpoint shifts combined.
            row['shorterAlternative'] = not row['allCheckpoints'] and distance+sum(offsets)/100<route['lengthM']
    return dict(result,chain=index,expected=gates,comparison=comparison,customEndpoints=custom,
                obstacle=obstacle,obstacleId=obstacle_id,evidence='detourSimulation')


def departure_trials(direction,start,end):
    """Replan from fixed points on the straight approach, independent of any recording."""
    distance = math.dist(start[::2],end[::2])
    rows = []
    for shift in (20,40,60):
        if shift>distance*.2:
            break
        point = [a+(b-a)*shift/distance for a,b in zip(start,end)]
        row = dict(shiftCm=shift)
        rows.append(row)
        try:
            _,prefix,segment = direction(start,point)
            if not segment or not segment['clear']:
                row['skipped'] = 'blocked' if segment else 'unverified'
                continue
            length,points,_ = direction(point,end)
            if (not length or math.dist(prefix[0],start)>65 or math.dist(points[-1],end)>65 or math.dist(points[0],point)>65 or
                math.dist(points[0][::2],point[::2])>1 or math.dist(prefix[-1],points[0])>1):
                row['skipped'] = 'offset'
                continue
            row.update(lengthM=length,points=points,approach=prefix[:-1])
        except ValueError:
            row['skipped'] = 'unreachable'
    return rows


def route_on_mesh(path,start,end,*,departures=False,surfaces=None):
    import navmesh
    payload = mesh_index(path,[start,end],route=True,surfaces=surfaces)
    def direction(a,b,*,any_angle=False):
        raw,segment = navmesh.path_with_segment(struct.pack('<6f',*local(a),*local(b))+payload,cache=True,any_angle=any_angle)
        coords = list(struct.iter_unpack('<3f',raw))
        check(len(coords)>=2 and math.dist(coords[0],local(a))<=1.4 and math.dist(coords[-1],local(b))<=1.4,
              'Brak dostępnej powierzchni w pobliżu.')
        length = sum(math.dist(p,q) for p,q in zip(coords,coords[1:]))
        points = [[round((v+offset)*100,2) for v,offset in zip(p,WORLD_ORIGIN)] for p in coords]
        return round(length,3),points,segment

    result = dict(source='Detour · Adanos cache',start=start,end=end)
    if surfaces is not None:
        # In-memory input for npc_trace only. Reuse exactly the tiles used for these paths.
        result['traceMesh'] = payload
    no_path = 0
    for key,a,b in [('forward',start,end),('reverse',end,start)]:
        try:
            distance,points,segment = direction(a,b)
            result[key+'M'],result[key+'PointsCm'] = distance,points
            if segment is not None:
                result[key+'Segment'] = segment
            # Keep A and B in the original order even for the return journey.
            ends = (points[0],points[-1]) if key=='forward' else (points[-1],points[0])
            result[key+'OffsetsCm'] = {name:dict(distance=round(math.dist(p,q),2),dy=round(q[1]-p[1],2))
                                       for name,p,q in zip('AB',(start,end),ends)}
            if departures and distance and max(v['distance'] for v in result[key+'OffsetsCm'].values())<=65:
                result[key+'Departures'] = departure_trials(direction,a,b)
                try:
                    length,variant,_ = direction(a,b,any_angle=True)
                    if not length:
                        result[key+'AnyAngle'] = dict(skipped='unreachable')
                    elif any(math.dist(variant[i],requested)>65 or math.dist(variant[i],points[i])>1
                             for i,requested in ((0,a),(-1,b))):
                        result[key+'AnyAngle'] = dict(skipped='offset')
                    else:
                        result[key+'AnyAngle'] = dict(lengthM=length,points=variant)
                except NotImplementedError:
                    result[key+'AnyAngle'] = dict(skipped='unverified')
                except ValueError:
                    result[key+'AnyAngle'] = dict(skipped='unreachable')
        except ValueError as exc:
            result[key+'Error'] = str(exc)
            no_path += isinstance(exc,navmesh.NoPath)
    if 'forwardError' in result and 'reverseError' in result and (surfaces is None or no_path!=2):
        raise ValueError('A → B · '+result['forwardError']+' · B → A · '+result['reverseError'])
    return result


def deployment_folder(game,engine_dir):
    target = game/engine_dir
    check(target.parent==game and target.name==engine_dir and target.resolve()==target
          and (target/'adanos.exe').is_file(), 'Invalid Adanos folder.')
    folder = target/'cache'/'navmesh'
    check(folder.resolve()==folder and (not folder.exists() or folder.is_dir()),'Invalid Adanos cache.')
    return folder


def terrain_targets(actions):
    points = []
    for action in actions:
        if action['mode']=='mesh':
            for group in action['faces'].values():
                for face in group:
                    points.extend(face['p'][i:i+3] for i in range(0,9,3))
        elif action['mode']!='image':
            points.append([action['x'],action['y'],action['z'],action['radius']])
    return points


def targets(studio):
    points = terrain_targets(studio.sculpt)
    points.extend(p for pair in studio.nav_plan.get('links',[]) for p in pair)
    points.extend(stroke[:4] for stroke in studio.nav_plan['strokes'])
    points.extend(move['xyz'] for move in studio.moves.values())
    return [list(p) for p in sorted(set(map(tuple,points)))]


def cache_plan(game,executable,studio):
    engine_dir = Path(executable).parent.name
    shared = shared_folder(Path(executable).parent)
    if shared:
        points = targets(studio)
        info = verify(shared,game,points)
        log = shared.parent/'Logs/viewer.log'
        return dict(engineDir=engine_dir,shared=True,points=points,match=info['match'],
                    logTime=log.stat().st_mtime_ns//1000000 if log.is_file() else 0,
                    files=inventory(shared))
    folder = deployment_folder(game,engine_dir)
    return dict(engineDir=engine_dir,existed=folder.exists(),files=inventory(folder))


def begin_session(game,active,plan):
    if plan.get('shared'):
        return
    folder = deployment_folder(game,plan['engineDir'])
    check(plan['existed']==folder.exists() and inventory(folder)==plan['files'],'Cache changed. Refresh the plan.')
    backup = active/'adanos-before'
    if folder.exists():
        folder.rename(backup)
        folder.mkdir()
    else:
        backup.mkdir()


def end_session(game,active,plan):
    if plan.get('shared'):
        return
    backup = active/'adanos-before'
    if not backup.exists():
        return  # Interrupted before the swap, or already restored.
    folder = deployment_folder(game,plan['engineDir'])
    check(backup.resolve()==backup and backup.is_dir() and inventory(backup)==plan['files'],
          'Adanos cache backup changed.')
    if folder.exists():
        inventory(folder)
        folder.rename(active/'adanos-session')
    if plan['existed']:
        backup.rename(folder)


def game_stopped():
    proc = subprocess.run(['tasklist.exe', '/FI', 'IMAGENAME eq adanos.exe', '/FO', 'CSV', '/NH'],
                          timeout=8, capture_output=True)
    check(proc.returncode == 0 and b'adanos.exe' not in proc.stdout.lower(), 'Close Adanos before changing its cache.')


def navigation_status(game, action='status', expected=None, folder=''):
    active, backup = paths(game,folder) if folder else paths(game)
    files = inventory(active)
    if backup is None:
        check(action=='status','The shared Adanos cache is read-only in Studio.')
        logs = [p for p in (active.parent/'Logs').glob('viewer*.log')
                if re.fullmatch(r'viewer(?:-\d+)?\.log',p.name) and p.is_file()]
        logs.sort(key=lambda p:p.stat().st_mtime_ns)
        sessions = {}
        for log in logs:
            session = last_session(active,game,log.name)
            if session:
                sessions[log.name] = session
        return dict(path=str(active),files=files,backup=[],shared=True,logs=list(sessions),sessions=sessions)
    saved = inventory(backup)
    status = dict(path=str(active), files=files, backup=saved)
    if action == 'status':
        return status
    check(expected == status, 'Cache changed. Refresh its status first.')
    check(not (active.parent.parent.parent/'BeliarDeploy/active').exists(),'Restore the active deployment first.')
    game_stopped()
    if action == 'prepare':
        check(files and not backup.exists(), 'No active cache or a backup already exists.')
        active.rename(backup)
        try:
            active.mkdir()
        except OSError:
            if not active.exists():
                backup.rename(active)
            raise
    elif action == 'restore':
        check(saved, 'No backup to restore.')
        held = active.with_name('navmesh.beliar-session-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        check(not held.exists() and held.resolve() == held, 'Cache destination is occupied.')
        if active.exists():
            active.rename(held)
        try:
            backup.rename(active)
        except OSError:
            if held.exists() and not active.exists():
                held.rename(active)
            raise
    else:
        raise ValueError('Unknown cache operation.')
    return navigation_status(game,folder=folder)
