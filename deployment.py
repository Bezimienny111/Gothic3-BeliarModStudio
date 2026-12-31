"""Direct installation of Studio changes as additional Gothic 3 Data layers."""
from datetime import datetime
import hashlib
import json
import mmap
from pathlib import Path
import re
import shutil
import subprocess
import uuid

import adanos_nav
from catalog import layers
from formats import LANGS, archive, check, pack, record, serialize, table, unpack
from profiles import classic_folder, fingerprint, inspect

STEMS = ('Quests','Infos','Templates','Projects_compiled','Strings',
         '_compiledMesh','_compiledMaterial','_compiledImage','Lightmaps')
ARCHIVE = re.compile('('+'|'.join(STEMS)+r')\.(?:mod|nod|[pmn][0-9]{2})')
# The optional folder guard relies on gCWorld::GetSaveGameFolder in this CP build.
CP_GAME_DLL = '4491a10cdd5908a6f6d9111e0bd5406add7a79901eeeb8d80f769858147a6ca4'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def closed():
    tasks = subprocess.run(['tasklist.exe','/NH','/FO','CSV'],capture_output=True,timeout=10)
    check(tasks.returncode==0 and not any(exe in tasks.stdout.lower()
          for exe in (b'"gothic3.exe"',b'"adanos.exe"')), 'Zamknij Gothic 3 i Adanosa.')


def engines(game, adanos=''):
    paths = {'classic':game/'Gothic3.exe'}
    folder = Path(adanos or game/'Adanos').resolve()
    if folder.parent==game and (folder/'adanos.exe').is_file():
        paths['adanos'] = folder/'adanos.exe'
    return {k:str(p) for k,p in paths.items() if p.is_file() and p.resolve()==p}


def next_layer(data, stem, alternative=False):
    check(stem in STEMS, 'Unknown Data layer.')
    base = 'nod' if alternative else 'mod'
    names = [stem+'.'+base]+[f'{stem}.{base[0]}{n:02}' for n in range(100)]
    for i,name in enumerate(names):
        if (data/name).exists():
            check((data/name).is_file(), 'Invalid layer · '+name)
            continue
        # Filling a gap can silently activate later archives in the same series.
        for later in names[i+1:]:
            path = data/later
            if not path.exists():
                break
            check(not archive(path.read_bytes()),'Przerwa w numeracji · '+name+' → '+later)
        return name
    raise ValueError('Brak miejsca w serii · '+stem)


def merge_strings(raw, patch):
    """Preserve the complete active table, including unrelated audio and revision data."""
    check(raw.startswith(b'\xff\xfe'), 'Expected UTF-16LE stringtable.ini.')
    text = raw.decode('utf-16')
    langs = re.search(r'(?m)^Languages=([^\r\n]+)',text)
    check(langs and langs[1].rstrip(';').split(';')==LANGS, 'Unknown stringtable.ini language order.')
    rows = {key.lower():(key,fields) for key,fields in table(patch)}
    check(rows and all(len(fields)>=20 for _,fields in rows.values()),'Invalid translation patch.')
    start = '[LocAdmin_Strings]'
    check(text.count(start)==1, 'Invalid LocAdmin_Strings.')
    head,body = text.split(start)
    section = re.search(r'(?m)^\[',body)
    at = section.start() if section else len(body)
    lines = body[:at].splitlines(keepends=True)
    found = set()
    for i,line in enumerate(lines):
        key,sep,_ = line.partition('=')
        name = key.strip().lower()
        if sep and name in rows:
            found.add(name)
            lines[i] = key+'='+';'.join(rows[name][1])+'\r\n'
    if lines and not lines[-1].endswith('\n'):
        lines.append('\r\n')
    for name,(key,fields) in rows.items():
        if name not in found:
            lines.append(key+'='+';'.join(fields)+'\r\n')
    merged = (head+start+''.join(lines)+body[at:]).encode('utf-16')
    result = {k.lower():fields for k,fields in table(merged)}
    check(all(result.get(k)==fields for k,(_,fields) in rows.items()),'String verification failed.')
    return merged


def active_entries(data, alternative, stem, filenames):
    """Resolve only requested paths, including deletions, in CP precedence order."""
    pending = {name.lower() for name in filenames}
    for path in reversed(list(layers(data,alternative,[]))):
        if path.stem.lower()!=stem:
            continue
        with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
            for entry in reversed(archive(raw)):
                key = entry[0].lower()
                if key in pending:
                    pending.remove(key)
                    yield path,entry[0],None if entry[5]&0x8000 else unpack(raw,entry)
                    if not pending:
                        return


def active_compiled_table(data, alternative, filename):
    """Resolve the winning installed BIN independently of the text sources."""
    for path,_,raw in active_entries(data,alternative,'projects_compiled',[filename]):
        if raw is not None:
            return path.name,raw


def strings_layer(data, patch, alternative, companion=False):
    check(not (data/'stringtable.ini').exists(), 'Data/stringtable.ini overrides archives.')
    for path,name,raw in active_entries(data,alternative,'strings',['stringtable.ini']):
        if companion and path.suffix[1].lower() not in ('c','n'):
            return None
        check(raw is not None, 'Deleted stringtable.ini.')
        return pack({name:merge_strings(raw,patch)})
    raise ValueError('Brak aktywnego stringtable.ini.')


def alternate_dialogues(catalog,changes):
    """Apply the same field edits to AB text as to the separately merged BIN."""
    by_path = {row['path'].lower():(key,row) for key,row in changes.items()}
    result = {}
    for path,name,raw in active_entries(catalog.game/'Data',True,'infos',by_path):
        if path.suffix[1].lower() not in ('c','n'):
            continue
        key,row = by_path[name.lower()]
        fields = record(raw) if raw else {}
        check(not row.get('new') and fields.get('Name','').lower()==key and
              fields.get('Deleted','').lower() not in ('1','true'),
              'Infos · konflikt alternatywnego balansu · '+name+' · '+path.name)
        original = catalog.rows['info'][key]['data']
        edited = row['data']
        for field in original.keys()-edited.keys():
            fields.pop(field,None)
        fields.update({k:v for k,v in edited.items() if v!=original.get(k)})
        if fields!=edited or path.suffix[1].lower()=='n':
            result[name] = serialize('info',fields)
    return result


def patch_classic(s,files,standard=None):
    """Merge changes into one balance's BINs. Skip shared sources on the second pass."""
    import compiled_infos
    import compiled_strings
    catalog = s.catalog
    data = catalog.game/'Data'
    patches,sources = {},{}
    alternative = catalog.alternative or standard is not None
    def source(key,filename):
        active = active_compiled_table(data,alternative,filename)
        if active and (standard is None or standard.get(key)!=active[0]):
            sources[key] = active[0]
            return active[1]

    if 'stringtable.ini' in files:
        original = source('compiledStrings','stringtable.bin')
        if original is not None:
            patches['stringtable.bin'] = compiled_strings.merge(original,files['stringtable.ini'])
    changes = {key:row for (kind,key),row in s.changes.items() if kind=='info'}
    if changes:
        original = source('compiledInfos',compiled_infos.FILENAME)
        if original is not None:
            patches[compiled_infos.FILENAME],missing = compiled_infos.merge(original,changes,catalog)
            if missing:
                sources['missingInfos'] = dict(count=len(missing),examples=missing[:5])
    if not patches:
        return sources
    name = 'Projects_compiled.'+('n0x' if alternative else 'm0x')
    raw = files.get(name)
    items = {e[0]:unpack(raw,e) for e in archive(raw)} if raw else {}
    check(not {k.lower() for k in items}.intersection(k.lower() for k in patches),'Duplicate BIN.')
    items.update(patches)
    result = pack(items)
    check({e[0]:unpack(result,e) for e in archive(result)}==items,'Invalid Projects_compiled.')
    files[name] = result
    return sources


def prepare(s, engine):
    c = s.catalog
    game, data = c.game, c.game/'Data'
    check(hasattr(s,'current'), 'Zapisz projekt przed instalacją.')
    check(data.resolve()==data and inspect(game)['valid'], 'Invalid installation.')
    check(engine in engines(game,s.adanos), 'Wybierz silnik z tej samej instalacji.')
    check(not (game/'BeliarDeploy'/'active').exists(), 'Najpierw wycofaj aktywne wdrożenie.')
    files = s.package()
    compiled = patch_classic(s,files) if engine=='classic' else {}
    report = s.package_report(files)
    check(not report['errors'],'\n'.join(report['errors']))
    # CP loads MOD after CPT even with AB enabled. A standalone NOD must
    # preserve the AB table's other records, without duplicating world layers.
    if engine=='classic' and not c.alternative and ('stringtable.ini' in files or 'Infos.m0x' in files):
        compiled['alternativeSignature'] = fingerprint(game,c.selected,c.preset,True)
        extra = patch_classic(s,files,standard=compiled)
        if 'Infos.m0x' in files:
            edits = {key:row for (kind,key),row in s.changes.items() if kind=='info'}
            texts = alternate_dialogues(c,edits)
            if texts:
                files['Infos.n0x'] = pack(texts)
                extra['infoFiles'] = len(texts)
        if 'stringtable.ini' in files:
            strings = strings_layer(data,files['stringtable.ini'],True,companion=True)
            if strings:
                files['Strings.n0x'] = strings
                extra['stringtableIni'] = True
        if extra:
            compiled['alternativeTables'] = extra
    output = {}
    warnings = list(report['warnings'])
    if engine=='classic' and 'stringtable.ini' in files and 'compiledStrings' not in compiled:
        warnings.append('Brak aktywnego stringtable.bin. Sprawdź teksty w grze.')
    if engine=='classic' and any(name.startswith('Infos.') for name in files) and 'compiledInfos' not in compiled:
        warnings.append('Brak aktywnego compiledinfos_G3_World_01.bin. Sprawdź dialogi w grze.')
    for tables in (compiled,compiled.get('alternativeTables',{})):
        if 'missingInfos' in tables:
            missing = tables['missingInfos']
            warnings.append('Dialogi źródłowe poza aktywną tabelą BIN. Sprawdź wersje Infos i Projects_compiled. · '
                            +tables['compiledInfos']+' · '+str(missing['count'])+' · '+', '.join(missing['examples']))
    if c.selected or c.preset or s.meta['dependencies']:
        warnings.append('Instalowane są wyłącznie zmiany projektu. Najpierw aktywuj wymagane mody w tej kopii gry.')
    if c.alternative:
        warnings.append('Włącz alternatywny balans w grze.')
    for name,raw in files.items():
        if name in ('mod.json','Readme/readme_pl.md'):
            continue
        if name=='stringtable.ini':
            stem = 'Strings'
            raw = strings_layer(data,raw,c.alternative)
        else:
            stem,ext = name.split('.')
            check(ext in ('m0x','n0x') and stem in STEMS,'Unsupported file · '+name)
        # A direct AB deployment must not leak edits into standard balancing.
        target = next_layer(data,stem,c.alternative or name.endswith('.n0x'))
        entries = archive(raw)
        check(entries and target not in output, 'Invalid archive · '+target)
        for e in entries:
            check(not (data/stem/e[0]).exists(), 'Loose override · '+e[0])
        output[target] = raw
    check(output, 'Brak archiwów do wdrożenia.')
    size = sum(map(len,output.values()))
    check(shutil.disk_usage(game).free>size+len(s.saved_project)+65536, 'Za mało miejsca na dysku.')
    plan = dict(project=s.meta['id'],game=str(game),data=str(data),engine=engine,
                executable=engines(game,s.adanos)[engine],signature=c.signature,projectHash=digest(s.saved_project),
                alternative=c.alternative,dependencies=s.meta['dependencies'],preset=c.preset,
                files={name:len(raw) for name,raw in output.items()},size=size,warnings=warnings,
                replacements=len(report['replaced']),newIssues=len(report['audit']['new']))
    plan.update(compiled)
    if report.get('navigation'):
        plan['navigation'] = report['navigation']
    if report.get('worldConflicts'):
        plan['worldConflicts'] = report['worldConflicts']
    if report.get('terrain'):
        plan['terrain'] = report['terrain']
    if engine=='adanos' and (s.sculpt or s.moves or s.instances or report.get('navigation')):
        plan['cache'] = adanos_nav.cache_plan(game,plan['executable'],s)
    plan['ticket'] = digest(json.dumps(plan,sort_keys=True).encode())
    return plan,output


def storage(game):
    folder = game/'BeliarDeploy'
    for p in (game/'Data',folder,folder/'active'):
        check(p.resolve()==p, 'Unexpected deployment directory.')
    return folder


def read_manifest(folder,game):
    record = json.loads((folder/'manifest.json').read_bytes())
    check(Path(record['game'])==game and re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{12}',record['id']),
          'Invalid deployment manifest.')
    check(record['hashes'] and record['files'].keys()==record['hashes'].keys()
          and all(ARCHIVE.fullmatch(n) for n in record['hashes']),
          'Invalid deployment filenames.')
    return record


def status(game,adanos=''):
    root = storage(game)
    active = root/'active'
    record = read_manifest(active,game) if active.is_dir() else None
    errors, pending, gaps = [], [], []
    if record:
        for name,expected in record['hashes'].items():
            live, saved = game/'Data'/name,active/name
            if live.exists() and saved.exists():
                errors.append('Konflikt plików · '+name)
                continue
            if saved.exists():
                pending.append(name)
            path = saved if saved.exists() else live
            if not path.is_file() or path.resolve()!=path or file_digest(path)!=expected:
                errors.append('Brak lub zmiana pliku · '+name)
                continue
            if path==live:
                stem,ext = name.split('.')
                start = int(ext[1:])+1 if ext[1:].isdigit() else 0
                if start:
                    base = {'p':'pak','m':'mod','n':'nod'}[ext[0]]
                    chain = [base]+[f'{ext[0]}{n:02}' for n in range(start-1)]
                    for suffix in chain:
                        previous = game/'Data'/(stem+'.'+suffix)
                        if not previous.is_file():
                            gaps.append(previous.name)
                            break
                for n in range(start,100):
                    later = game/'Data'/f'{stem}.{ext[0]}{n:02}'
                    if not later.exists():
                        break
                    if archive(later.read_bytes()):
                        errors.append('Późniejsza warstwa · '+later.name)
                        break
    cache = None
    if record and record.get('cache'):
        plan = record['cache']
        if plan.get('shared'):
            try:
                engine = adanos_nav.deployment_folder(game,plan['engineDir']).parent.parent
                folder = adanos_nav.shared_folder(engine)
                check(folder,'Missing shared cache.')
                cache = adanos_nav.verify(folder,game,plan['points'],plan)
            except (ValueError,OSError) as exc:
                # Cache inspection must never prevent restoring the Data layers.
                cache = dict(shared=True,ready=False,errors=[str(exc)])
        elif not (active/'adanos-before').is_dir():
            pending.append('Adanos cache')
        else:
            folder = adanos_nav.deployment_folder(game,record['cache']['engineDir'])
            cache = adanos_nav.verify(folder)
    available = engines(game,adanos)
    return dict(game=str(game),engines=available,active=record,cache=cache,errors=errors,pending=pending,
                classicFolder=classic_folder() if 'classic' in available else None,
                gaps=gaps,verified=bool(record and not errors and not pending and not gaps))


def history(game):
    result = []
    for path in sorted(storage(game).glob('????????-??????-????????????'),reverse=True):
        if path.is_dir() and path.resolve()==path:
            result.append(read_manifest(path,game))
    return result


def restore(game, expected):
    root = storage(game)
    active = root/'active'
    closed()
    info = status(game)
    record = info['active']
    check(record and record['id']==expected, 'Wdrożenie zmieniło się. Odśwież stan.')
    check(not info['errors'],'\n'.join(info['errors']))
    destination = root/record['id']
    check(not destination.exists(), 'Folder historii jest zajęty.')
    if record.get('cache'):
        adanos_nav.end_session(game,active,record['cache'])
    for name in record['hashes']:
        if name not in info['pending']:
            (game/'Data'/name).rename(active/name)
    active.rename(destination)
    return dict(restored=record['id'],backup=str(destination))


def install(s,engine,expected):
    game = s.catalog.game
    root = storage(game)
    active = root/'active'
    closed()
    plan,output = prepare(s,engine)
    check(plan['ticket']==expected,'Plan instalacji zmienił się. Sprawdź podgląd ponownie.')
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:12]
    stage = root/('pending-'+stamp)
    stage.mkdir(parents=True)
    hashes = {}
    for name,raw in output.items():
        path = stage/name
        path.write_bytes(raw)
        hashes[name] = digest(raw)
        check(file_digest(path)==hashes[name],'Błąd zapisu · '+name)
    record = dict(plan,id=stamp,hashes=hashes)
    (stage/'project.json').write_bytes(s.saved_project)
    (stage/'manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),'utf-8')
    c = s.catalog
    closed()
    check(s.current.read_bytes()==s.saved_project and fingerprint(game,c.selected,c.preset,c.alternative)==c.signature,
          'Projekt lub źródła zmieniły się podczas instalacji.')
    if 'alternativeSignature' in plan:
        check(fingerprint(game,c.selected,c.preset,True)==plan['alternativeSignature'],
              'Projekt lub źródła zmieniły się podczas instalacji.')
    # The directory rename reserves one deployment per Data directory across GUI and CLI.
    stage.rename(active)
    try:
        for name in output:
            target = game/'Data'/name
            check(not target.exists(),'Warstwa już istnieje · '+name)
            (active/name).rename(target)
        if plan.get('cache'):
            adanos_nav.begin_session(game,active,plan['cache'])
        info = status(game,s.adanos)
        check(info['verified'],'\n'.join(info['errors']+info['gaps']+info['pending']))
        return info
    except Exception:
        restore(game,stamp)
        raise


def launch(game,adanos,engine,*,expected_folder=None):
    profile = inspect(game)
    check(profile['valid'], 'Invalid installation.')
    info = status(game,adanos)
    check(not info['active'] or info['verified'], 'Sprawdź aktywne wdrożenie.')
    check(engine in info['engines'],'Silnik nie należy do tej instalacji.')
    exe = Path(info['engines'][engine])
    closed()
    if expected_folder is not None:
        check(engine=='classic' and profile['version']=='1.75.20108.14',
              'The save folder check requires classic CP 1.75.20108.14.')
        dll = game/'Game.dll'
        check(dll.is_file() and file_digest(dll)==CP_GAME_DLL,'Unverified Game.dll for the CP save folder check.')
        folder = classic_folder()
        check(expected_folder.is_absolute() and folder and Path(folder)==expected_folder,
              'Unexpected or unknown CP save folder. Check classicFolder in deploy status.')
    args = [str(exe)]
    if engine=='adanos':
        args.extend(['--game',str(game)])
    process = subprocess.Popen(args,cwd=exe.parent)
    return dict(executable=str(exe),pid=process.pid)
