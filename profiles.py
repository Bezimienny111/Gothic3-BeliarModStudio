"""Local installation profiles, source order and world sector membership."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import uuid

from formats import check, genome

HOME = Path(__file__).resolve().parent
CONFIG = HOME/'Local'/'profiles.json'


def root(path):
    folder = Path(str(path).strip().strip('"')).expanduser().resolve()
    if folder.name.lower() in ('gothic3.exe','adanos.exe') and folder.is_file():
        folder = folder.parent
    if folder.name.lower() in ('data','adanos') and (folder.parent/'Data').is_dir():
        folder = folder.parent
    return folder


def read_config():
    if not CONFIG.exists():
        return dict(active='', profiles={})
    return json.loads(CONFIG.read_text('utf-8-sig'))


def atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    with temp.open('xb') as f:
        f.write(raw)
    temp.replace(path)


def installations():
    config = read_config()
    from catalog import GAME
    paths = [GAME, HOME.parent/'Gothic 3']
    steam = [Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Steam']
    if os.name == 'nt':
        import winreg
        for hive, key, field in [
            (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam','SteamPath'),
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam','InstallPath')]:
            try:
                with winreg.OpenKey(hive, key) as handle:
                    steam.append(Path(winreg.QueryValueEx(handle,field)[0]))
            except OSError:
                pass
        for key in (r'SOFTWARE\WOW6432Node\GOG.com\Games',r'SOFTWARE\GOG.com\Games'):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,key) as games:
                    for i in range(winreg.QueryInfoKey(games)[0]):
                        try:
                            with winreg.OpenKey(games, winreg.EnumKey(games,i)) as game:
                                paths.append(Path(winreg.QueryValueEx(game,'path')[0]))
                        except OSError:
                            pass
            except OSError:
                pass
    for folder in set(steam):
        paths.append(folder/'steamapps/common/Gothic 3')
        vdf = folder/'steamapps/libraryfolders.vdf'
        if vdf.is_file():
            for value in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text('utf-8',errors='replace')):
                paths.append(Path(value.replace('\\\\','\\'))/'steamapps/common/Gothic 3')
    found = [str(p) for p in dict.fromkeys(paths) if (p/'Gothic3.exe').is_file() and (p/'Data').is_dir()]
    return dict(**config, found=found, override=os.environ.get('GOTHIC3_DIR',''))


def remember(name, game, adanos='', test=False):
    check(isinstance(name,str) and 0 < len(name.strip()) <= 80, 'Invalid profile name.')
    config = read_config()
    name = name.strip()
    config['profiles'][name] = dict(game=str(game), adanos=str(adanos), test=bool(test))
    config['active'] = name
    atomic(CONFIG, json.dumps(config, ensure_ascii=False, indent=2).encode())


def presets(game):
    result = {}
    for p in sorted((game/'presets').glob('*/preset.json')):
        try:
            ids = json.loads(p.read_text('utf-8-sig'))['modIds']
            check(isinstance(ids,list) and all(isinstance(s,str) for s in ids), 'Invalid modIds')
            result[p.parent.name] = dict(ids=ids, files=sorted(f.name for f in p.parent.iterdir()
                                        if f.is_file() and f != p))
        except (ValueError, KeyError, TypeError, OSError) as exc:
            result[p.parent.name] = dict(error=str(exc),ids=[],files=[])
    return result


def classic_folder():
    """CP 1.75 gCWorld::GetSaveGameFolder uses CSIDL_PERSONAL and an ANSI path."""
    if os.name!='nt':
        return None
    import ctypes
    shell = ctypes.windll.shell32
    ansi = ctypes.create_string_buffer(260)
    wide = ctypes.create_unicode_buffer(260)
    try:
        if shell.SHGetFolderPathA(None,5,None,0,ansi) or shell.SHGetFolderPathW(None,5,None,0,wide):
            return None
        if ansi.value.decode('mbcs')!=wide.value or not Path(wide.value).is_absolute():
            return None
        folder = Path(wide.value)/'gothic3'
        return str(folder.resolve()) if len(ansi.value)+len(b'\\gothic3\\')<260 else None
    except (OSError,UnicodeError,RuntimeError):
        return None


def inspect(path, adanos=''):
    game = root(path)
    data = game/'Data'
    exe = game/'Gothic3.exe'
    engine = Path(adanos or os.environ.get('BELIAR_ADANOS_DIR') or game/'Adanos').resolve()
    if engine.name.lower() == 'adanos.exe':
        engine = engine.parent
    checks = {'Gothic3.exe':exe.is_file(), 'Data':data.is_dir()}
    for stem in ('Templates','Projects_compiled','Quests','Infos','Strings'):
        p = data/(stem+'.pak')
        try:
            with p.open('rb') as f:
                checks[p.name] = f.read(8)[4:] == b'G3V0'
        except OSError:
            checks[p.name] = False
    version = ''
    if os.name == 'nt' and exe.is_file():
        import ctypes as c
        dll = c.windll.version
        size = dll.GetFileVersionInfoSizeW(str(exe),None)
        buf = c.create_string_buffer(size)
        ptr, length = c.POINTER(c.c_uint32)(), c.c_uint()
        if size and dll.GetFileVersionInfoW(str(exe),0,size,buf) and dll.VerQueryValueW(
                buf,'\\',c.byref(ptr),c.byref(length)) and length.value >= 16:
            version = '.'.join(map(str,[ptr[2]>>16,ptr[2]&65535,ptr[3]>>16,ptr[3]&65535]))
    tools = {'Data · write':os.access(data,os.W_OK),'Mods':(game/'Mods').is_dir(), 'Mods · write':os.access(game/'Mods' if (game/'Mods').exists() else game,os.W_OK),
             'Studio · write':os.access(HOME,os.W_OK), 'Adanos':(engine/'adanos.exe').is_file(),
             'NxCooking.dll':(game/'NxCooking.dll').is_file(), 'terrain_cook.exe':(HOME/'build/terrain_cook.exe').is_file(),
             'navmesh.exe':(HOME/'build/navmesh.exe').is_file(), 'Node.js':bool(shutil.which('node')),
             '_compiledMesh.pak':(data/'_compiledMesh.pak').is_file()}
    from native_navigation import tools as navigation_tools
    nav = navigation_tools()
    tools.update({'XNAV · jjs.exe':Path(nav['jjs']).is_file(),'XNAV · g3dit.jar':Path(nav['g3dit']).is_file()})
    return dict(game=str(game), adanos=str(engine), checks=checks, tools=tools, version=version,
                classicFolder=classic_folder() if checks['Gothic3.exe'] else None,
                valid=all(checks.values()), presets=presets(game))


def resolve(mods, selected=(), ids=(), sort=False):
    """Preserve the explicit order unless sorting was requested. Add missing prerequisites."""
    lookup = defaultdict(list)
    for folder, mod in mods.items():
        lookup[mod['id'].casefold()].append(folder)
    def find(key):
        names = lookup[key.casefold()]
        check(len(names)==1, f'Missing or ambiguous mod ID · {key}')
        return names[0]
    wanted = list(dict.fromkeys([find(key) for key in ids]+list(selected)))
    if not sort:
        resolve(mods,wanted,sort=True)  # Check cycles even for an explicit custom order.
    result, stack, notes, conflicts = [], set(), [], []
    def visit(folder):
        if folder in result:
            return
        check(folder in mods, f'Missing mod · {folder}')
        check(folder not in stack, f'Dependency cycle · {folder}')
        stack.add(folder)
        mod = mods[folder]
        check(not mod.get('error'), f'{folder} · {mod.get("error")}')
        for dep in mod['dependencies']:
            other = find(dep)
            if sort or other not in wanted:
                visit(other)
        stack.remove(folder)
        result.append(folder)
    for folder in wanted:
        visit(folder)
    active = {mods[k]['id'].casefold() for k in result}
    check(len(active)==len(result), 'Duplicate mod ID.')
    for i, folder in enumerate(result):
        meta = mods[folder]
        for dep in meta['dependencies']:
            if result.index(find(dep)) > i:
                notes.append(f'{folder} ← {dep}')
        for key in meta['incompatibles']:
            if key.casefold() in active:
                conflicts.append(f'{folder} × {key}')
        if meta['matches']:
            notes.append(f'{folder} ≡ Data · '+', '.join(meta['matches']))
    return dict(selected=result, added=[v for v in result if v not in wanted], notes=notes, conflicts=conflicts)


def readme_hints(game,mods,selected):
    """Report unselected IDs mentioned in instructions without changing the manifest order."""
    lookup = defaultdict(list)
    for folder,meta in mods.items():
        if not meta.get('error'):
            lookup[meta['id'].casefold()].append(folder)
    hints = []
    for folder in selected:
        seen = set(selected)
        for file in ('readme_pl.md','readme_gb.md','readme_en.md'):
            try:
                with (game/'Mods'/folder/'Readme'/file).open('rb') as stream:
                    text = stream.read(8192).decode('utf-8-sig',errors='replace')
            except OSError:
                continue
            for line in re.findall(r'(?im)^[ \t]*(?:Wymagane|Wymaga|Requires|Required|Dependencies)[ \t]*:[ \t]*(.+)$',text):
                for name in re.split('[,;]',line):
                    matches = lookup.get(name.strip().casefold(),[])
                    if len(matches)==1 and matches[0] not in seen:
                        seen.add(matches[0])
                        hints.append(dict(mod=folder,file='Readme/'+file,mentioned=matches[0]))
    return hints


def plan(game, selected=(), preset='', sort=False, mods=None):
    from catalog import discover
    ids = []
    if preset:
        item = presets(game).get(preset)
        check(item and not item.get('error'), 'Unknown or invalid preset · '+preset)
        ids = item['ids']
    if mods is None:
        mods = discover(game)
    order = resolve(mods, selected, ids, sort)
    order['readmeHints'] = readme_hints(game,mods,order['selected'])
    return order


def source_files(game, selected, preset, alternative):
    # Portable snapshot of relevant archives, loose files and selected packages.
    from catalog import layers
    data = game/'Data'
    files = set(layers(data,alternative,[]))
    for f in data.iterdir():
        if not alternative and re.fullmatch(r'\.(?:cpt|nod|[cn]\d\d)',f.suffix,re.I):
            continue
        if f.is_file() and (f.stem.lower().startswith('_compiled') or f.suffix.lower() in ('.ini','.wrldatasc')):
            files.add(f)
        elif f.is_dir() and f.name.lower() in ('projects_compiled','templates','infos','quests','strings',
                                               '_compiledmesh','_compiledimage','_compiledmaterial'):
            files.update(p for p in f.rglob('*') if p.is_file())
    for folder in [game/'Mods'/k for k in selected]+([game/'presets'/preset] if preset else []):
        files.update(p for p in folder.rglob('*') if p.is_file())
    result = {}
    for path in sorted(files):
        stat = path.stat()
        result[path.relative_to(game).as_posix().lower()] = [stat.st_size,str(stat.st_mtime_ns)]
    return result


def fingerprint(game, selected, preset, alternative, files=None):
    if files is None:
        files = source_files(game,selected,preset,alternative)
    snapshot = hashlib.sha256(json.dumps([selected,preset,alternative],ensure_ascii=False).encode())
    for name,(size,time) in files.items():
        snapshot.update(name.encode())
        snapshot.update(struct.pack('<QQ',size,int(time)))
    return snapshot.hexdigest()


def is_cstat(path):
    """Mods can append a town and faction after the CStat marker."""
    return re.search(r'_cstat(?:_[^/\\]+)?\.node$',path,re.I) is not None


class Sectors:
    def __init__(self):
        self.flags = {}
        self.members = defaultdict(set)
        self.layers = {}
        self.by_file = {}
        self.skipped = []
        self.errors = []
        self.unresolved = {}

    def config(self, raw, source):
        data = raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig',errors='replace')
        inside = False
        for line in data.splitlines():
            line = line.partition(';')[0].strip()
            if line.startswith('['):
                inside = line.lower() == '[sector.list]'
            if inside and '=' in line:
                key,value = (v.strip().lower() for v in line.split('=',1))
                if value in ('true','false','1','0'):
                    self.flags[key] = (value in ('true','1'),source)

    def sector(self, path, raw):
        if raw.startswith(b'GENOMFLE'):
            end, names, _ = genome(raw)
            raw = raw[14:end]
        else:
            names = None
        version, dynamic, static = struct.unpack_from('<HII',raw)
        check(version==27 and dynamic+static <= 100000, 'Unknown SECDAT')
        pos = 10
        result = []
        missing = []
        for i in range(dynamic+static):
            n, = struct.unpack_from('<H',raw,pos)
            pos += 2
            if names is None:
                name = raw[pos:pos+n].decode('latin1')
                pos += n
            elif n>=len(names):
                # Each reference is a fixed-width index. Never guess a missing layer's name.
                missing.append(('.lrentdat' if i<dynamic else '.node',n))
                continue
            else:
                name = names[n]
            result.append((name.lower(),i<dynamic))
        check(pos == len(raw), 'Unknown SECDAT length')
        if missing:
            self.unresolved[path] = dict(names=len(names),resolved=len(result),missing=missing)
        sector = Path(path).stem.lower()
        for key in result:
            self.members[key].add(sector)

    def references(self, path):
        p = Path(path)
        key = p.stem.lower()
        dynamic = p.suffix.lower()=='.lrentdat'
        names = self.members.get((key,dynamic),set())
        if not names and not dynamic:
            names = self.members.get((re.sub(r'_(cstat|cdyn|cnav|cvis)$','',key),False),set())
        return names

    def status(self, path):
        names = self.references(path)
        flags = [self.flags.get(k,(None,''))[0] for k in names]
        state = 'active' if any(flags) else 'disabled' if flags and all(v is False for v in flags) else 'unknown'
        self.layers[path] = [state,sorted(names)]
        name = Path(path).name
        if self.by_file.setdefault(name,state)!=state:
            self.by_file[name] = 'unknown'
        if state=='disabled':
            self.skipped.append(path)
        return state
