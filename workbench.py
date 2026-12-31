"""Shared GUI and CLI operations on local Studio projects."""
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import uuid

from formats import LANGS, archive, check, table, unpack
from conflicts import compare_file, compare_text
from profiles import atomic, fingerprint, source_files, resolve, HOME


def source_diff(s, files=None):
    current = s.catalog.snapshot if files is None else files
    return [k for k in sorted(current.keys() | s.snapshot.keys()) if current.get(k)!=s.snapshot.get(k)]


def changes(s):
    before = s.baseline
    now = {tuple(i) for i in s.audit.issues}
    touched = set(s.changes)
    for uid in s.instances.keys() | s.moves.keys():
        entry = s.catalog.world.objects.get(s.moves.get(uid,{}).get('copyOf',uid))
        actor = s.catalog.scene.actors.get(uid)
        if entry or actor:
            name = (entry or actor)[2].lower()
            touched.update((kind,name) for kind in ('npc','item','enclave'))
    affected = set(touched)
    for node in touched:
        for a,b,_ in s.audit.edges.get(node,()):
            affected.update((a,b))
    for kind,key in list(affected):
        if kind=='info':
            for a,b,_ in s.audit.edges.get((kind,key),()):
                affected.update(v for v in (a,b) if v[0]=='quest')
    relevant = [i for i in s.audit.issues if tuple(i) not in before or tuple(i[1:3]) in affected]
    return dict(issues=relevant, new=sorted(now-before), resolved=sorted(before-now),
                inherited=len(now & before), baseline=len(before), affected=sorted(affected))


def world_diff(s):
    from collections import defaultdict
    from meshes import describe
    c = s.catalog
    rows = defaultdict(list)
    for uid,move in s.moves.items():
        src = move.get('copyOf',uid)
        obj = describe(c.world,src)
        original = None if 'copyOf' in move else obj['matrix'][12:15]
        rows[obj['path'].lower()].append([obj['name']+' · '+uid,original,move])
    for uid,changes in s.instances.items():
        actor = c.scene.read(uid)
        for field,value in changes.items():
            rows[actor['path'].lower()].append([actor['name']+' · '+uid+' · '+field,actor['fields'].get(field),value])
    return rows


def world_conflicts(catalog,files):
    """Only flag sources that differ and that this project will actually replace."""
    seen,overrides,errors = {},[],[]
    for package,data in files.items():
        if not package.lower().startswith(('projects_compiled.','_compiledmesh.','lightmaps.')):
            continue
        if package.lower().startswith('lightmaps.'):
            from meshes import MeshLibrary
            maps = MeshLibrary(catalog, 'Lightmaps')
        for entry in archive(data):
            name = entry[0]
            key = name.replace('\\','/').lower()
            if key in seen:
                errors.append(f'Powtórzona warstwa świata · {name} · {seen[key]} + {package}')
            seen[key] = package
            chain = catalog.world_overrides.get(key,[])
            if key.endswith(('.xcmsh','.xnvmsh')) and hasattr(catalog,'meshes'):
                chain = catalog.meshes.sources(Path(key).name)
            if package.lower().startswith('lightmaps.') and key.endswith('.xlmp'):
                chain = maps.sources(Path(key).name)
            if chain:
                overrides.append(dict(path=name,sources=chain,winner=chain[-1],package=package))
    return overrides,errors


def preflight(s, files, sources):
    c = s.catalog
    world = world_diff(s)
    overrides,errors = world_conflicts(c,files)
    warnings,replaced,models,lightmaps = [],[],{},{}
    if overrides:
        warnings.append('Różne wersje zastępowanych warstw świata · '+str(len(overrides)))
    if getattr(s,'current',None) and (not s.current.is_file() or s.current.read_bytes()!=s.saved_project):
        errors.append('Projekt zmieniono na dysku. Otwórz go ponownie.')
    live = source_files(c.game,c.selected,c.preset,c.alternative)
    if s.signature != c.signature or c.signature != fingerprint(c.game,c.selected,c.preset,c.alternative,live):
        errors.append('Zmienione źródła. Porównaj instalację i otwórz właściwy profil.')
    from catalog import discover
    mods = discover(c.game)
    try:
        plan = resolve(mods,ids=s.meta['dependencies'])
        errors.extend(plan['conflicts'])
        errors.extend('Brak zależności pośredniej · '+k for k in plan['added'])
    except ValueError as exc:
        errors.append(str(exc))
    destination = c.game/'Mods'/('ZZ_G3S_'+s.meta['id'])
    occupied = destination.exists() or any(m['id'].casefold()==s.meta['id'].casefold() for m in mods.values())
    if occupied:
        warnings.append('Zajęty folder lub ID moda · '+str(destination))
    deps = {d.casefold() for d in s.meta['dependencies']}
    known = {m['id'].casefold() for m in mods.values() if not m.get('error')}
    if s.meta['id'].casefold() in deps or len(deps)!=len(s.meta['dependencies']):
        errors.append('Powtórzone ID lub zależność od własnego projektu.')
    for key in sorted(deps-known):
        errors.append('Brak zależności · '+key)
    for key in set(d.casefold() for d in s.meta['incompatibles']) & deps:
        errors.append('Konflikt · '+key)
    for folder in c.selected:
        mod = c.mods[folder]
        if mod['id'].casefold() not in deps:
            warnings.append('Poza manifestem · '+folder)
        for key in mod.get('incompatibles',[]):
            if key.casefold() in deps:
                errors.append('Konflikt · '+folder+' × '+key)
        for key in mod.get('dependencies',[]):
            if key.casefold() not in deps:
                warnings.append(f'{folder} ← {key}')
    for name, raw in files.items():
        if name == 'stringtable.ini':
            for key, values in table(raw):
                old = c.rows['text'].get(key.lower())
                if old:
                    replaced.append(compare_text(key,old,values,name))
        if not name.endswith(('.m0x','.n0x')):
            continue
        for e in archive(raw):
            path = e[0]
            key = path.lower()
            if name.lower().startswith('_compiledmesh.') and '_landscape_cell_' in key and key.endswith('.xcmsh'):
                models[Path(key).name] = unpack(raw,e)
            if name.lower().startswith('lightmaps.') and key.endswith('.xlmp'):
                lightmaps[Path(key).name] = unpack(raw,e)
            source = c.providers.get(key)
            if source:
                old = None
                if key.endswith('.tple'):
                    for (kind,k),row in s.changes.items():
                        if row['path'].lower()==key:
                            old = c.templates.get((kind,k))
                            break
                elif key.endswith(('.info','.quest')):
                    from formats import serialize
                    kind = Path(key).suffix[1:]
                    for row in c.rows[kind].values():
                        if row['path'].lower()==key:
                            old = serialize(kind,row['data'])
                            break
                if old:
                    replaced.append(compare_file(path,old,unpack(raw,e),source,name,False))
                else:
                    replaced.append(dict(name=path,source=source,status='Cała warstwa',changes=world.get(key,[])))
            elif name.startswith('_compiled') and hasattr(c,'meshes') and Path(key).name in c.meshes.files:
                replaced.append(dict(name=path,source=c.meshes.files[Path(key).name][0].name,
                                     status='Cała siatka',changes=[]))
    if c.matched:
        warnings.append('Data ≡ Mods · '+', '.join(c.matched))
    for path in sorted(sources.keys() & {r['name'] for r in replaced}):
        if c.sectors.layers.get(path,[''])[0]=='unknown':
            warnings.append('Nieustalony stan sektora · '+path)
    if s.nav_plan.get('strokes') and not s.nav_plan.get('native'):
        warnings.append('Maski NavMesh pozostają w Studio.')
    if s.nav_plan.get('links') and not s.nav_plan.get('native'):
        warnings.append('XNAV · wyłączony eksport połączeń A–B.')
    terrain = None
    if models:
        import terrain_checks
        terrain,notes = terrain_checks.inspect(c,models,s.sculpt,lightmaps)
        warnings.extend(notes)
    delta = changes(s)
    if any(i[0]=='error' for i in delta['new']):
        warnings.append('Nowe błędy kontroli. Sprawdź powiązania przed instalacją.')
    return dict(errors=sorted(set(errors)), notices=warnings, replaced=replaced, worldConflicts=overrides, audit=delta,
                terrain=terrain,
                game=str(c.game), preset=c.preset, signature=c.signature, sourceDiff=source_diff(s,live),
                destination=str(destination), occupied=occupied, free=shutil.disk_usage(c.game).free)


def archive_version(s, path):
    if not path.is_file():
        return
    raw = path.read_bytes()
    target = s.projects.parent/'Historia'/path.stem/(datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:
        f.write(raw)


def versions(s):
    folder = s.projects.parent/'Historia'/s.meta['id']
    return sorted((p.stem for p in folder.glob('*.json')), reverse=True)


def project_data(s, other='', version=''):
    if version:
        check(version in versions(s), 'Invalid version.')
        path = s.projects.parent/'Historia'/s.meta['id']/(version+'.json')
    else:
        check(other in s.project_list(), 'Invalid project.')
        path = s.projects/(other+'.json')
    return json.loads(path.read_bytes())


def compare_projects(s, other='', version=''):
    def flatten(data):
        result = {k:v for k,v in data.items() if k not in ('edits','moves','instances','sculpt','worldSources','sourceFiles')}
        for row in data['edits']:
            path = row['kind']+'/'+row['name']
            fields = row['data']
            if isinstance(fields,dict):
                result.update({path+'/'+k:v for k,v in fields.items()})
            else:
                result.update({path+'/'+lang:fields[2*i:2*i+2] for i,lang in enumerate(LANGS)})
            result[path] = {k:v for k,v in row.items() if k!='data'}
        for key in ('moves','instances'):
            for uid,value in data.get(key,{}).items():
                result[key+'/'+uid] = value
        for i,op in enumerate(data.get('sculpt',[])):
            result[f'sculpt/{i}'] = op
        return result
    def brief(value):
        text = json.dumps(value,ensure_ascii=False,sort_keys=True)
        return text if len(text)<500 else text[:400]+' … '+hashlib.sha256(text.encode()).hexdigest()[:12]
    check(hasattr(s,'saved_project'), 'Save the project first.')
    a,b = map(flatten,(json.loads(s.saved_project),project_data(s,other,version)))
    return [[key,brief(a.get(key)),brief(b.get(key))] for key in sorted(a.keys() | b.keys()) if a.get(key)!=b.get(key)]


def translations(s, changed=False):
    buf = io.StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(['ID',*LANGS])
    for key,row in s.rows['text'].items():
        if not changed or ('text',key) in s.changes:
            writer.writerow([row['name'], *row['data'][:20:2]])
    return buf.getvalue()


def read_translations(s, text):
    reader = csv.reader(io.StringIO(text.lstrip('\ufeff'),newline=''), strict=True)
    header = next(reader,[])
    check(len(header)>1 and header[0]=='ID' and len(set(header))==len(header)
          and all(k in LANGS for k in header[1:]), 'CSV · ID, '+', '.join(LANGS))
    seen, edits, warnings = set(), [], []
    for line, row in enumerate(reader,2):
        check(len(row)==len(header) and row[0].strip(), f'CSV · {line}')
        name = row[0]
        key = name.lower()
        check(key not in seen, 'Duplicate ID · '+name)
        seen.add(key)
        old = s.rows['text'].get(key)
        data = old['data'].copy() if old else ['']*20
        for col, value in zip(header[1:],row[1:]):
            index = 2*LANGS.index(col)
            if data[index]==value:
                continue
            check(not re.search(r'[;\r\n\0]',value), f'CSV · {line} · {col}')
            tokens = r'%[0-9.$]*[sdif]|\{[^{}]+\}|<[^>]+>'
            if Counter(re.findall(tokens,data[index] or data[0])) != Counter(re.findall(tokens,value)):
                warnings.append(name+' · '+col)
            data[index] = value
        if not old or data != old['data']:
            edits.append(dict(kind='text',name=old['name'] if old else name,data=data,create=not old))
    return edits,warnings


def csv_preview(s, edits, warnings):
    rows = []
    for edit in edits:
        old = s.rows['text'].get(edit['name'].lower(),{}).get('data',['']*20)
        for i,lang in enumerate(LANGS):
            before,after = old[2*i],edit['data'][2*i]
            if before!=after:
                rows.append([edit['name'],lang,before,after])
    return dict(changes=len(edits),cells=len(rows),warnings=warnings,preview=rows[:100])


def resources(s, term, limit=100):
    from textures import database
    db = database(s.catalog)
    result = []
    q = term.casefold().strip()
    check(q and 1 <= limit <= 500, 'Search term / limit')
    for kind in s.rows:
        for name,title,extra,source,_ in s.summaries(kind):
            if q in ' '.join((name,title,extra)).casefold():
                result.append([kind,name,title,source])
                if len(result)>=limit:
                    break
    for kind, entries in [('mesh',s.catalog.meshes.files),('material',db.shaders.files),
                          ('image',db.images.files),('world',s.catalog.providers),('mod',s.catalog.mods)]:
        found = [name for name in entries if q in name.casefold()]
        result.extend([kind,n,'',''] for n in found[:limit])
    result.extend(['object',name,model,uid] for uid,(_,_,name,xyz,model,*_) in s.catalog.world.objects.items()
                  if q in (name+' '+(model or '')).casefold())
    result.sort(key=lambda r:r[1].casefold()!=q)
    return result[:limit]


def draft(s, action, data=None):
    key = hashlib.sha256(s.catalog.signature.encode()+getattr(s,'saved_project',b'')).hexdigest()
    path = HOME/'Local'/'Drafts'/s.meta['id']/(key+'.json')
    if action=='write':
        check(data and data.keys() <= {'edits','moves','sculpt','navPlan'}, 'Invalid draft.')
        atomic(path,json.dumps(data,ensure_ascii=False).encode())
    if action=='read':
        return json.loads(path.read_bytes())
    return datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec='seconds') if path.is_file() else ''


def preview(s, kind, key):
    from meshes import MeshLibrary, describe
    from formats import genome
    check(kind in ('npc','item'), 'Expected item or NPC.')
    c = s.catalog
    if not hasattr(c,'meshes'):
        c.meshes = MeshLibrary(c)
    base = s.rows[kind][key].get('base',key)
    items = {}
    for uid,entry in c.world.objects.items():
        if entry[2].lower()==base and entry[5]==kind and entry[4] and entry[4] not in items:
            items[entry[4]] = describe(c.world,uid)
            if len(items)>=8:
                break
    raw = c.templates[kind,base]
    names = genome(raw)[1]
    assets = sorted(set(n.lower() for n in names if n.lower().endswith(('.xact','.xcmsh','.xlmsh'))))
    for model in assets:
        if model in c.meshes.files and model not in items and len(items)<8:
            items[model] = dict(uid=model,model=model,kind=kind,name=base,path=s.rows[kind][key]['path'],
                                bounds=None,static=False,matrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1])
    equipment,groups = [],[]
    if kind=='npc':
        row = s.rows[kind][key]
        fields = {**c.equipment.get(base,{}),**row['data']}
        groups = [v for k,v in fields.items() if k.startswith('TreasureSet') and v]
        lookup = {v:k for k,v in s.item_guids().items()}
        for uid in c.scene.by_name.get(base,[]):
            if uid in c.scene.inventories:
                stacks = s.stock(uid)['stacks']
                equipment.append([uid,[[lookup.get(t['guid'],t['guid']),t['amount']] for t in stacks]])
    return dict(assets=assets,equipment=equipment,groups=groups,objects=list(items.values()),
                meshes={name:c.meshes.get(name) for name in items},
                palette=[[v['uid'],v['name'],name,kind,False,0] for name,v in items.items()])


def test_package(s, action):
    """Only Studio-owned, byte-verified folders can be moved out of a test profile."""
    game = s.catalog.game
    name = 'ZZ_G3S_'+s.meta['id']
    folder = game/'Mods'/name
    store = game/'BeliarTest'/name
    journal = store/'state.json'
    check(action in ('status','install','restore'), 'Unknown test action.')
    check(folder.resolve()==folder and store.resolve()==store, 'Unexpected test directory.')
    state = json.loads(journal.read_bytes()) if journal.is_file() else {}
    if action=='status':
        return dict(folder=str(folder), active=bool(state), occupied=folder.exists())
    check(s.test_profile, 'Select a test profile.')
    from profiles import read_config
    profile = read_config()['profiles'].get(s.profile,{})
    check(profile.get('test') and Path(profile['game']).resolve()==game, 'Test profile changed.')
    store.mkdir(parents=True,exist_ok=True)
    if action=='restore':
        check(state and folder.is_dir(), 'No active Studio test.')
        files = {f.relative_to(folder).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                 for f in folder.rglob('*') if f.is_file()}
        check(files==state['files'], 'Test files changed. Restore cancelled.')
        saved = store/uuid.uuid4().hex
        folder.rename(saved)
        atomic(journal,b'{}')
        return dict(folder=str(saved))
    check(not state and not folder.exists(), 'Test destination occupied.')
    result = s.export()
    files = {n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in result['files']}
    atomic(journal,json.dumps(dict(files=files)).encode())
    return result
