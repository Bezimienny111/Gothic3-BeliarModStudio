"""Overlay the selected launcher packages on the local game without changing it."""
from collections import defaultdict
from pathlib import Path
import json
import filecmp
import re
import struct
import math
import os
import zlib
from profiles import Sectors, fingerprint, is_cstat, presets

from formats import LANGS, Template, archive, check, genome, layer_series, record, table, unpack, u32
from navigation import Network
from native import Scene, guid
from worldedit import World, RECORD
from conflicts import compare_file, compare_text
from inventory import stack_rows

GAME = Path(os.environ.get('GOTHIC3_DIR', r'D:\Steam\steamapps\common\Gothic 3')).resolve()
KINDS = ('quest', 'info', 'item', 'npc', 'text', 'treasure', 'enclave')
STEMS = ('Quests', 'Infos', 'Templates', 'Projects_compiled', 'Strings')
EXTENSIONS = ('.quest', '.info', '.tple', '.lrentdat', '.ini', '.lrtpl', '.lrtpldat', '.node', '.xnav', '.secdat', '.wrldatasc')
ERRORS = (ValueError, KeyError, IndexError, struct.error, zlib.error, OSError)


def discover(game):
    mods = {}
    installed = defaultdict(list)
    for path in (game/'Data').iterdir():
        if path.is_file() and path.stem.lower() in map(str.lower, STEMS):
            installed[path.stem.lower(), path.stat().st_size].append(path)
    for folder in sorted((game/'Mods').glob('*')):
        if not folder.is_dir():
            continue
        files = [p.name for p in folder.iterdir() if p.is_file()]
        try:
            meta = json.loads((folder/'mod.json').read_text('utf-8-sig'))
            check(isinstance(meta, dict) and isinstance(meta.get('id'), str) and meta['id']
                  and isinstance(meta.get('title'), str) and meta['title']
                  and all(isinstance(meta.get(k), list) and all(isinstance(x, str) for x in meta[k])
                          for k in ('dependencies', 'authors', 'incompatibles')), 'Niepoprawny mod.json')
        except (ValueError, OSError) as exc:
            meta = dict(id=folder.name, error=str(exc))
        matches = []
        for name in files:
            path = folder/name
            if path.stem.lower() not in map(str.lower, STEMS) or path.suffix.lower() not in ('.m0x', '.n0x'):
                continue
            for layer in installed[path.stem.lower(), path.stat().st_size]:
                if layer.suffix[1:2].lower() == path.suffix[1].lower() and filecmp.cmp(layer, path, shallow=False):
                    matches.append(layer.name)
        mods[folder.name] = dict(meta, files=files, matches=matches)
    return mods


def layers(folder, alternative, warnings, reports=None):
    files = {f.name.lower(): f for f in folder.iterdir() if f.is_file()}
    for stem in STEMS:
        for ext in layer_series(alternative):
            prefix = stem.lower()+'.'
            index = 0
            if prefix+ext in files:
                yield files[prefix+ext]
                while (key := f'{prefix}{ext[0]}{index:02}') in files:
                    yield files[key]
                    index += 1
            for key, path in files.items():
                if re.fullmatch(re.escape(prefix)+ext[0]+r'\d\d', key) and int(key[-2:]) >= index:
                    msg = f'Przerwa w numeracji. Pominięto {path.name}.'
                    warnings.append(msg)
                    if reports is not None:
                        expected = f'{stem}.{ext[0]}{index:02}' if prefix+ext in files else f'{stem}.{ext}'
                        try:
                            entries = len(archive(path.read_bytes()))
                        except ERRORS:
                            entries = None
                        reports[msg] = dict(files=[str(path)], level='Informacja' if entries == 0 else 'Sprawdź',
                            meaning=f'Studio zakończyło odczyt serii po napotkaniu braku {expected}.',
                            impact='Pominięte archiwum jest puste. Nie tracisz żadnych wpisów.' if entries == 0 else
                                   (f'Poza indeksem pozostaje {entries} wpisów.' if entries else 'Nie potwierdzono zawartości późniejszej warstwy.'),
                            fix='Nie trzeba nic zmieniać. Nie zmieniaj numeracji ręcznie.' if entries == 0 else
                                'Sprawdź kolejność i kompletność paczek w launcherze. Porównaj z oryginalnym zestawem moda i ponownie wczytaj źródła.')


def hierarchy_detail(raw, names, end):
    count = u32(raw, 148)
    children = set()
    for offset in range(end-16, max(151, end-8*count-1), -8):
        parent, child = u32(raw, offset), u32(raw, offset+4)
        if not parent < child < count or child in children:
            break
        children.add(child)
    detail = f' · obiekty {count} · potwierdzone powiązania {len(children)}'
    if len(children) != count-2:
        return detail
    index = sum(range(count))-sum(children)
    start = next(m.start() for i,m in enumerate(RECORD.finditer(raw,152,end)) if i == index)
    p = start+48+20*raw[start+4]
    key = struct.unpack_from('<H',raw,p-2)[0]
    name = names[key] if key < len(names) else ''
    xyz = ' / '.join(f'{v:.0f}' for v in struct.unpack_from('<3f',raw,p+48))
    return (detail+f' · brak potwierdzonego rodzica dla wpisu nr {index} (indeks od 0)'
            f' · {name} · GUID {guid(raw[p-39:p-23])} · XYZ {xyz}')


def explanation(reason):
    if 'nagłówek Genome' in reason:
        return dict(level='Ograniczenie odczytu',
            meaning='Plik nie ma nagłówka GENOMFLE oczekiwanego przez czytnik. Może zawierać starszy format lub sam nagłówek innego typu.',
            impact='Studio pomija ten plik podczas indeksowania. Powiązane pozycje i obiekty mogą nie pojawić się na mapie. Nie przesądza to o działaniu gry.',
            fix='Porównaj rozmiar i format wskazanego pliku z oryginałem. Jeśli jest identyczny, pozostaw go bez zmian. Do edycji potrzebny będzie czytnik tego wariantu.')
    if 'tabela Genome' in reason:
        return dict(level='Ograniczenie odczytu',
            meaning='Czytnik nie znalazł tabeli nazw we wskazanym miejscu pliku. Pozycja 0 oznacza brak standardowego adresu tabeli.',
            impact='Nazwy, odwołania i obiekty z tego pliku nie trafiły do indeksu. Kontrola dostępności może zgłaszać brak przedmiotów.',
            fix='Sprawdź, czy kolejna paczka zastępuje ten sam plik. Porównaj z oryginałem lub otwórz kopię w g3dit. Nie wpisuj adresu tabeli ręcznie.')
    if 'hierarchia obiektów' in reason:
        return dict(level='Ograniczenie edycji',
            meaning='Warstwa opisuje, które elementy należą do obiektu, np. głowa i pancerz do postaci. Lista tych powiązań jest niepełna lub niespójna.',
            impact='Odczytane wcześniej pozycje mogą być widoczne na mapie. Edytor 3D pomija przekształcenia tej warstwy, aby nie rozdzielić powiązanych obiektów.',
            fix='Jeśli nie edytujesz tej warstwy, możesz pracować dalej. W przeciwnym razie otwórz jej kopię w g3dit. Wyszukaj wpis po GUID, porównaj jego rodzica i elementy podrzędne z wersją źródłową moda. Przywróć powiązanie tylko wtedy, gdy znasz właściwego rodzica. Po poprawce wczytaj źródła ponownie.')
    if 'zależności' in reason:
        return dict(level='Sprawdź', meaning='Paczka wymienia inny mod jako wymagany.',
            impact='Może brakować szablonów, tekstów lub warunków dialogów.',
            fix='W Źródłach użyj „Zaznacz zależności”. Jeżeli paczki brakuje, sprawdź folder Mods i zgodność z Data.')
    if 'konflikt z' in reason or 'zastępuje pliki' in reason:
        return dict(level='Sprawdź', meaning='Paczki deklarują niezgodność lub nadpisują te same pliki.',
            impact='W późniejszej warstwie mogą zniknąć zmiany wcześniejszego moda.',
            fix='Otwórz Konflikty, porównaj obie wersje i sprawdź zalecaną kolejność lub poprawkę zgodności.')
    return dict(level='Sprawdź', meaning='Nie udało się w pełni odczytać danych źródłowych.',
                impact='Część wpisów może być niepełna lub niedostępna w edytorze.',
                fix='Sprawdź wskazaną paczkę na kopii i porównaj ją z oryginałem. Po korekcie ponownie wczytaj źródła.')


def entities(raw, end, names):
    # Entity v83, name index and the two affine matrices (world and local).
    for hit in re.finditer(rb'\x53\x00\x01\x00', raw, 0):
        pos = hit.start()+43
        if pos+128 > end:
            break
        if raw[pos+60:pos+64] != b'\0\0\x80?' or raw[pos+124:pos+128] != b'\0\0\x80?':
            continue
        index, = struct.unpack_from('<H', raw, pos-2)
        mat = struct.unpack_from('<16f', raw, pos)
        if index < len(names) and names[index] and mat[3::4] == (0, 0, 0, 1) and all(
                math.isfinite(x) and abs(x) < 1000000 for x in mat[12:15]):
            yield names[index], [round(x, 3) for x in mat[12:15]], pos


def positions(raw):
    end, names, _ = genome(raw)
    for name, xyz, _ in entities(raw, end, names):
        yield name, xyz


def blank(text):
    return text.strip() in ('', '-', 'P', '---')


class Catalog:
    def __init__(self, game, selected=(), alternative=False, progress=None, preset=''):
        self.game = game
        self.selected = list(selected)
        self.alternative = alternative
        self.mods = discover(game)
        check(all(k in self.mods for k in selected), 'Nie znaleziono moda. Sprawdź profil instalacji.')
        self.preset = preset
        self.presets = presets(game)
        check(not preset or preset in self.presets, 'Unknown preset.')
        from profiles import source_files
        self.snapshot = source_files(game,self.selected,preset,alternative)
        self.signature = fingerprint(game,self.selected,preset,alternative,self.snapshot)
        self.sectors = Sectors()
        self.inactive = defaultdict(list)
        self.providers = {}
        self.world_overrides = {}
        self.matched = []
        self.origins = {}
        self.rows = {k: {} for k in KINDS}
        self.locations = defaultdict(list)
        self.scene = Scene()
        self.world = World()
        self.navigation = Network(self.world)
        self.objects = set()
        self.warnings = []
        self.reports = {}
        self.duplicates = []
        self.conflicts = defaultdict(list)
        self.overlaps = []
        self.layers = []
        self.helpers = {}
        self.templates = {}
        self.skills = {}
        self.item_guids = {}
        self.loot = {}
        self.distribution = {}
        self.equipment = {}
        self.files = {}
        folder = game/'Data'
        archives = list(layers(folder, alternative, self.warnings, self.reports))
        for i, path in enumerate(archives, 1):
            if progress:
                progress(f'Archiwum {i} z {len(archives)} · {path.name}')
            self.load_archive(path, '')
        active = {source for source, _ in self.layers}
        self.origins = {'Data/'+name: folder for folder, mod in self.mods.items()
                        for name in mod['matches'] if 'Data/'+name in active}
        if progress:
            progress('Sprawdzanie plików poza archiwami i wybranych modów')
        self.loose(folder, '')
        selected_ids = {self.mods[name]['id'].casefold() for name in selected}
        self.packages = [(mod, game/'Mods'/mod) for mod in selected]
        if preset:
            self.packages.append(('preset:'+preset, game/'presets'/preset))
        for mod, folder in self.packages:
            if progress:
                progress('Mods · '+mod)
            if mod.startswith('preset:'):
                self.read_package(folder, mod)
                continue
            check(mod in self.mods, f'Nie znaleziono moda {mod}')
            meta = self.mods[mod]
            for dependency in meta.get('dependencies', []):
                if dependency.casefold() not in selected_ids:
                    self.warnings.append(f'{mod} • nie wybrano zależności {dependency}. Sprawdź zawartość Data.')
            for conflict in meta.get('incompatibles', []):
                if conflict.casefold() in selected_ids:
                    self.warnings.append(f'{mod} • konflikt z {conflict}.')
            self.read_package(folder, mod, meta['matches'], active)
            if meta.get('error'):
                self.warnings.append(f'{mod} • {meta["error"]}')
        self.index(progress)
        if self.scene.unread:
            self.warnings.append(f'Nie odczytano wyposażenia części obiektów świata • {self.scene.unread}')
        if progress:
            progress('Łączenie stref nawigacji')
        self.navigation.connect()
        if self.conflicts:
            for (prev, mod), paths in self.conflicts.items():
                self.warnings.append(f'{mod} zastępuje pliki z {prev} • {len(paths)} • '+', '.join(paths[:3]))
        self.files.clear()

    def read_package(self, folder, mod, matches=(), active=()):
        for ext in ['m0x'] + (['n0x'] if self.alternative else []):
            for stem in STEMS:
                path = folder/f'{stem}.{ext}'
                if path.exists():
                    if any('Data/'+name in active and Path(name).stem.lower()==stem.lower()
                           and Path(name).suffix[1:2].lower()==ext[0] for name in matches):
                        self.matched.append(f'{mod}/{path.name}')
                    self.load_archive(path, mod)
        self.loose(folder, mod)

    def loose(self, folder, mod):
        for stem in STEMS:
            if (folder/stem).is_dir():
                for path in (folder/stem).rglob('*'):
                    if path.is_file() and path.suffix.lower() in EXTENSIONS:
                        name = path.relative_to(folder/stem).as_posix()
                        self.overlay(name, path.read_bytes(), str(path), mod)
        if (folder/'stringtable.ini').is_file():
            self.texts((folder/'stringtable.ini').read_bytes(), f'{folder.name}/stringtable.ini', mod)
        for path in (folder/'G3_World_01.wrldatasc', folder/'Projects_compiled/G3_World_01/G3_World_01.wrldatasc'):
            if path.is_file():
                self.sectors.config(path.read_bytes(), str(path))

    def overlay(self, name, raw, source, mod):
        key = name.replace('\\','/').lower()
        previous = self.files.get(key)
        if key.endswith(('.node','.lrentdat','.xnav')):
            if raw is None:
                self.world_overrides.pop(key,None)
            elif previous:
                if previous[1]!=raw:
                    self.world_overrides.setdefault(key,[previous[2]]).append(source)
                elif key in self.world_overrides:
                    self.world_overrides[key][-1] = source
        if previous and mod and previous[3] != mod:
            if previous[3]:
                self.conflicts[previous[3], mod].append(name)
            self.overlaps.append(compare_file(name, previous[1], raw, previous[2], source, bool(previous[3])))
        if raw is None:
            self.files.pop(key, None)
        else:
            self.files[key] = name, raw, source, mod

    def load_archive(self, path, mod):
        source = f'{path.parent.name}/{path.name}'
        try:
            data = path.read_bytes()
            entries = archive(data)
            self.layers.append([source, len(entries)])
            for entry in entries:
                name = entry[0]
                key = name.lower()
                if not key.endswith(EXTENSIONS):
                    continue
                if entry[5] & 0x8000:
                    self.overlay(name, None, source, mod)
                    continue
                if key.endswith('g3_world_01.wrldatasc'):
                    self.sectors.config(unpack(data, entry), source)
                elif key.endswith('stringtable.ini'):
                    self.texts(unpack(data, entry), source, mod)
                elif not key.endswith('.ini'):
                    raw = unpack(data, entry)
                    if key.endswith('.node') and not is_cstat(key) and not any(tag in raw for tag in
                            (b'gCNavZone_PS', b'gCNavPath_PS', b'gCAIHelper_FreePoint_PS', b'gCInteraction_PS',
                             b'gCInventory_PS')):
                        self.overlay(name,None,source,mod)
                        continue
                    self.overlay(name, raw, source, mod)
        except ERRORS as exc:
            self.warnings.append(f'{source} • {exc}')

    def texts(self, raw, source, mod):
        rows = self.rows['text']
        if not mod:
            rows.clear()
            self.duplicates = [d for d in self.duplicates if d[0] != 'text']
        seen = set()
        for key, fields in table(raw):
            low = key.lower()
            if low in seen:
                self.duplicates.append(('text', low, source, source))
            seen.add(low)
            if mod and low in rows and rows[low]['mod'] != mod:
                self.overlaps.append(compare_text(key, rows[low], fields, source))
            rows[low] = dict(name=key, data=fields, source=source, mod=mod, path='stringtable.ini')

    def index(self, progress=None):
        skipped = defaultdict(list)
        identifiers = {}
        for key,(path,raw,source,mod) in self.files.items():
            if key.endswith('.secdat'):
                try:
                    self.sectors.sector(path,raw)
                except ERRORS:
                    self.sectors.errors.append(path)
            elif key.endswith(('.lrentdat','.node','.tple','.info','.quest','.xnav')):
                self.providers[key] = source
        if self.sectors.unresolved:
            message = f'SECDAT · Brakujące nazwy warstw · {len(self.sectors.unresolved)}'
            self.warnings.append(message)
            self.reports[message] = dict(level='Sprawdź',files=list(self.sectors.unresolved),
                meaning='Indeks warstwy wykracza poza tabelę nazw w pliku SECDAT.',
                impact='Studio zachowuje poprawne powiązania. Warstwa bez nazwy może pozostać widoczna po wyłączeniu sektora.',
                fix='W Narzędziach otwórz Sektory i sprawdź typ warstwy oraz indeks. Porównaj SECDAT z oryginałem moda przed zmianą kolejności ładowania.')
        if self.sectors.errors:
            message = f'SECDAT · {len(self.sectors.errors)}'
            self.warnings.append(message)
            self.reports[message] = dict(level='Sprawdź',files=self.sectors.errors,
                meaning='Nie udało się powiązać części warstw z listą sektorów.',
                impact='Niepotwierdzone pozycje mogą pozostać na mapie mimo wyłączenia w grze.',
                fix='Porównaj plik .secdat z aktywnym modem. W Narzędziach wybierz Sektory i filtr Nieustalone.')
        for i, (key, (path, raw, source, mod)) in enumerate(self.files.items(), 1):
            if progress and (i % 100 == 1 or len(raw) > 1024**2):
                progress(f'Indeksowanie plików · {i} z {len(self.files)} · {Path(path).name}')
            try:
                if key.endswith(('.lrentdat','.node')) and self.sectors.status(path)=='disabled':
                    if key.endswith('.lrentdat'):
                        end, names, _ = genome(raw)
                        for name, xyz, _ in entities(raw, end, names):
                            self.inactive[name.lower()].append([xyz, path, source])
                    continue
                if key.endswith('stringtable.ini'):
                    self.texts(raw, source, mod)
                    continue
                if key.endswith('navigationmap.xnav'):
                    self.navigation.load_map(path,raw)
                    continue
                if key.endswith(('.node', '.lrentdat')) and (b'gCNavZone_PS' in raw or b'gCNavPath_PS' in raw):
                    self.navigation.add(raw,path)
                    self.navigation.layers[path] = raw
                if key.endswith(('.lrentdat', '.node')):
                    end, names, _ = genome(raw)
                    if is_cstat(key):
                        try:
                            self.world.scenery(path, raw, names)
                        except ERRORS as exc:
                            self.world.background(raw, names)
                            skipped[source, 'Ograniczony odczyt CStat • '+str(exc)].append(path)
                        if 'gCInteraction_PS' not in names and 'gCInventory_PS' not in names:
                            continue
                    objects = list(entities(raw, end, names))
                    if key.endswith('.lrentdat'):
                        for name, xyz, _ in objects:
                            self.locations[name.lower()].append([xyz, Path(path).name, source])
                    self.scene.index(path, source, raw, names, objects)
                    if key.endswith('_shyb.node') and 'gCAIHelper_FreePoint_PS' in names:
                        from scenery import RoutineLayer
                        layer = RoutineLayer(raw,names)
                        helpers = dict(layer.helpers(names))
                        if helpers:
                            self.world.layers[path] = layer
                            self.world.objects.update((uid,(path,*entry)) for uid,entry in helpers.items())
                            # Some SHyb helpers store 0.9999989 in the last matrix element.
                            self.scene.points.update((uid,[entry[1],entry[2]]) for uid,entry in helpers.items())
                    if raw[14:22] == b'GENOMEDL' and len(raw) >= 200 and u32(raw, 39)+43 == end:
                        self.world.index(path, raw, names, objects)
                        self.scene.files[path] = raw, names
                    continue
                if key.endswith(('.lrtpl', '.lrtpldat')):
                    if Path(key).stem == 'food_world':
                        self.helpers[Path(key).suffix] = raw
                    continue
                if key.endswith('.tple'):
                    if 'deleted_' in key or not raw.startswith(b'GENOMFLE'):
                        continue
                    if not any(token in raw for token in (b'gCNPC_PS', b'gCItem_PS', b'gCTreasureSet_PS',
                                                         b'gCEnclave_PS', b'gCSkill_PS', b'gCMagic_PS')):
                        continue
                    t = Template(raw)
                    kind, name = t.kind, t.name
                    if 'gCSkill_PS' in t.names or 'gCMagic_PS' in t.names:
                        skill = name.lower()
                        if self.skills.setdefault(skill,t.guids[1])!=t.guids[1]:
                            self.skills[skill] = None
                    self.objects.add(name.lower())
                    if kind == 'other' or name.lower().startswith(('deleted_', 'copy of ')):
                        continue
                    fields = {}
                    for uid in t.guids:
                        if uid in identifiers:
                            prev, old_name, old_mod = identifiers[uid]
                            if old_mod or mod:
                                self.overlaps.append(dict(name=str(uid), status='Kolizja GUID', source=prev,
                                    target=source, mods=bool(old_mod and mod), kind=kind, key=name.lower(),
                                    changes=[['Szablon', old_name, path]]))
                        identifiers[uid] = source, path, mod
                    self.templates[kind, name.lower()] = raw
                    if kind == 'item':
                        self.item_guids[name.lower()] = str(t.guids[1])
                    elif kind == 'npc':
                        self.equipment[name.lower()] = {k: v[0] for k, v in t.properties().items()
                                                        if k.startswith('TreasureSet')}
                    elif kind == 'treasure':
                        self.distribution[name.lower()] = t.properties().get('TreasureDistribution', (None,))[0]
                        try:
                            self.loot[name.lower()] = stack_rows(t)
                        except ERRORS as exc:
                            self.warnings.append(f'{name} • brak odczytu zawartości • {exc}')
                            self.loot[name.lower()] = None
                elif key.endswith(('.quest', '.info')):
                    fields = record(raw)
                    kind = 'quest' if key.endswith('.quest') else 'info'
                    name = fields.get('Name')
                    if not name or fields.get('Deleted', '').lower() in ('1', 'true'):
                        continue
                else:
                    continue
                low = name.lower()
                old = self.rows[kind].get(low)
                if old:
                    self.duplicates.append((kind, low, old['path'], path))
                    if mod or old['mod']:
                        self.overlaps.append(dict(name=name, status='Kolizja ID', source=old['source'],
                            target=source, mods=bool(old['mod'] and mod), kind=kind, key=low,
                            changes=[['Plik', old['path'], path]]))
                self.rows[kind][low] = dict(name=name, data=fields, path=path, source=source, mod=mod)
            except ERRORS as exc:
                detail = path
                if 'nagłówek Genome' in str(exc):
                    variant = 'wariant GENOMEDL' if raw.startswith(b'GENOMEDL') else 'brak GENOMFLE'
                    if raw.startswith(b'GENOMEDL') and len(raw) == 10:
                        variant = 'tylko nagłówek GENOMEDL i numer wersji, brak danych obiektów'
                    detail += f' · {len(raw)} B · {variant}'
                if 'tabela Genome' in str(exc) and len(raw) >= 14:
                    detail += f' · {len(raw)} B · pozycja tabeli {u32(raw, 10)}'
                if 'hierarchia obiektów' in str(exc) and key.endswith('.lrentdat'):
                    detail += hierarchy_detail(raw, names, end)
                skipped[source, str(exc)].append(detail)
        for (src, reason), files in skipped.items():
            msg = f'{src} • {reason} • liczba plików {len(files)}'
            self.warnings.append(msg)
            self.reports[msg] = dict(files=files, **explanation(reason))

    def summary(self):
        return dict(game=str(self.game), mods=self.mods, origins=self.origins, selected=self.selected, alternative=self.alternative,
                    preset=self.preset, presets=self.presets, matched=self.matched,
                    sectors=dict(flags=self.sectors.flags, layers=self.sectors.layers, skipped=self.sectors.skipped,
                                 errors=self.sectors.errors, unresolved=self.sectors.unresolved),
                    layers=self.layers, warnings=self.warnings, locations=sum(map(len, self.locations.values())),
                    languages=LANGS, editable=len(self.world.objects),
                    reports={msg: self.reports.get(msg) or explanation(msg) for msg in self.warnings})
