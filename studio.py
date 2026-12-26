"""Project state and non-destructive launcher export."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
import uuid

from analysis_g3 import Audit, COLUMNS, commands, spawn_position
from catalog import Catalog, GAME, KINDS, discover
from formats import LANGS, Template, archive, check, pack, serialize, unpack
from native import template_nav
from inventory import RULES
import sculpt as terrain_edit

TEMPLATES = ('item', 'npc', 'treasure', 'enclave')

HOME = Path(__file__).resolve().parent
PROJECTS = HOME/'Projekty'
DEFAULT = dict(id='MojaPrzygoda', title='Moja przygoda', category='Story', authors=[],
               dependencies=[], incompatibles=[], description='', language='Polish')
IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z_0-9-]{0,89}')


def initial(kind, name):
    if kind == 'quest':
        return dict(Name=name, Type='0', FinishedQuests='', LogTopic='QUEST_'+name, ExperiencePoints='100',
                    PoliticalSuccess='0', PoliticalSuccessAmount='0', EnclaveSuccess='', EnclaveSuccessAmount='0',
                    JobSuccess='0', JobSuccessAmount='0', Folder='Myrtana/Ardea/', DeliveryEntities='',
                    DeliveryAmounts='1', DeliveryCounter='0', DestinationEntity='', RunningTimeYears='0',
                    RunningTimeDays='0', RunningTimeHours='0', AttribSuccess='', AttribSuccessAmount='0',
                    PoliticalFailure='0', PoliticalFailureAmount='0', EnclaveFailure='', EnclaveFailureAmount='0')
    if kind == 'info':
        return dict(Name=name, SortID='10000', Owner='', InfoGiven='false', Parent='', Quest='',
                    ConditionType='3', InfoType='3', GoldCost='0', CondOwnerNearEntity='', Folder='Myrtana/Ardea/',
                    CondPlayerKnows='', CondPlayerKnowsNot='', CondPlayerPartyMember='', CondItemContainer='',
                    CondItems='', CondItemAmounts='', CondWearsItem='', CondHasSkill='', CondReputGroup='',
                    CondReputAmount='', CondReputRelation='', CondPAL='', CondSecondaryNPC='',
                    CondSecondaryNPCstates='', SuppressLog='false', ClearChildren='false', Permanent='false',
                    **dict.fromkeys(COLUMNS, ''), TeachSkill='', TeachAttrib='', TeachAttribValue='0')
    if kind == 'text':
        return ['']*20
    raise ValueError('Wskaż szablon wzorcowy.')


def validate_meta(meta):
    check(IDENTIFIER.fullmatch(meta['id']) and not Path(meta['id']+'.json').is_reserved(),
          'Identyfikator projektu powinien mieć od 1 do 90 znaków ASCII. Zacznij od litery lub _.')
    check(meta['title'].strip() and meta['language'] in LANGS, 'Sprawdź tytuł i język.')
    for field in ('authors', 'dependencies', 'incompatibles'):
        check(isinstance(meta[field], list) and all(isinstance(s, str) for s in meta[field]), field)


class Studio:
    def __init__(self, game=GAME, selected=(), alternative=False, projects=PROJECTS, progress=None):
        self.catalog = Catalog(game, selected, alternative, progress)
        self.projects = projects
        self.meta = {**DEFAULT, 'dependencies': [self.catalog.mods[m]['id'] for m in selected]}
        number = 1
        while (projects/(self.meta['id']+'.json')).exists():
            number += 1
            self.meta.update(id=f"MojaPrzygoda{number}", title=f"Moja przygoda {number}")
        self.changes = {}
        self.instances = {}
        self.moves = {}
        self.sculpt = []
        if progress:
            progress('Sprawdzanie powiązań i zadań')
        self.refresh()

    def refresh(self):
        self.rows = {k: v.copy() for k, v in self.catalog.rows.items()}
        for (kind, key), row in self.changes.items():
            self.rows[kind][key] = row
        self.locations = self.catalog.world.sync(self.moves, self.catalog.locations)
        self.audit = Audit(self.catalog, self.rows, self.meta['language'], self.instances, self.locations)

    def project_list(self):
        return sorted(p.stem for p in self.projects.glob('*.json'))

    def world(self):
        from terrain import NORTH, WEST, WIDTH
        net = self.catalog.navigation
        spawns = []
        for key, row in self.rows['info'].items():
            for slot, (cmd, _, _, obj, arg, _) in enumerate(commands(row['data'])):
                if cmd == 'spawn' and (xyz := spawn_position(arg)):
                    spawns.append([obj, xyz, key, row['source'], slot, arg])
        scene = self.catalog.scene
        inventories = [[uid, name.lower(), xyz] for uid, (_, _, name, xyz, _) in scene.actors.items()
                       if uid in scene.inventories]
        return dict(west=WEST, north=NORTH, width=WIDTH, places=net.places, inventories=inventories,
                    locations=self.locations, spawns=spawns, zones=list(net.zones.values()),
                    paths=[line for a, links in net.neighbors.items() for b, line in links if a < b])

    def state(self):
        column = 2*LANGS.index(self.meta['language'])
        result = {}
        for kind, rows in self.rows.items():
            summary = []
            for key, row in rows.items():
                fields = row['data']
                if kind == 'text':
                    title = fields[column]
                    extra = fields[0] or fields[6]
                else:
                    label = fields.get('LogTopic', '') if kind == 'quest' else 'fo_'+key
                    text = self.rows['text'].get(label.lower())
                    title = text['data'][column] if text else ''
                    extra = fields.get('Folder', '') if kind == 'quest' else row['path'].rsplit('/', 1)[0]
                    if kind == 'info':
                        title = fields.get('Owner', '')
                        extra = fields.get('Quest', '') or fields.get('Parent', '')
                origin = row['mod'] or self.catalog.origins.get(row['source'], '')
                summary.append([row['name'], title, extra, origin, (kind, key) in self.changes])
            result[kind] = summary
        return dict(**self.catalog.summary(), rows=result, issues=self.audit.issues, meta=self.meta,
                    projects=self.project_list(), count=len(self.changes)+len(self.instances.keys() | self.moves.keys())+len(self.sculpt),
                    sculpt=self.sculpt,
                    moves=self.moves, movedFiles=list(self.catalog.world.grouped()),
                    instances=[dict(id=uid, name=self.catalog.scene.actors[uid][2],
                                    path=self.catalog.scene.actors[uid][0]) for uid in self.instances])

    def branch(self, key):
        infos = self.rows['info']
        children = defaultdict(list)
        parents = {}
        for id_, row in infos.items():
            parent = row['data'].get('Parent', '').strip().lower()
            parents[id_] = parent
            children[parent].append(id_)
        root = key
        path = set()
        while parents[root] in infos and root not in path:
            path.add(root)
            root = parents[root]
        issue = 'Pętla rodziców' if root in path else (
            'Brak rodzica '+parents[root] if parents[root] else '')
        nodes = {}
        pending = [root]
        while pending:
            id_ = pending.pop()
            if id_ in nodes:
                continue
            data = infos[id_]['data']
            nested = sorted(children[id_], key=lambda k: infos[k]['data'].get('SortID', '').zfill(12))
            nodes[id_] = dict(data=data, children=nested)
            pending.extend(nested)
        return dict(root=root, nodes=nodes, issue=issue)

    def settings(self, kind, key):
        scene = self.catalog.scene
        actors = []
        for uid in scene.by_name.get(key, []):
            actor = scene.read(uid)
            actor['fields'].update(self.instances.get(uid, {}))
            actors.append(actor)
        result = dict(actors=actors, points=scene.points,
                      towns={uid: name for uid, (_, parts, name, *_) in scene.actors.items()
                             if 'gCEnclave_PS' in parts})
        if kind == 'npc':
            row = self.rows[kind][key]
            t = Template(self.catalog.templates[kind, row.get('base', key)])
            if t.lookup(t.start+556) == 'gCNavigation_PS':
                result['routines'] = row.get('extra', {}).get('routines') or template_nav(t)[3]
        return result

    def item_guids(self):
        return {**self.catalog.item_guids,
                **{key: item['guids'][1] for (kind, key), item in self.changes.items()
                   if kind == 'item' and item.get('new')}}

    def stock(self, uid):
        scene = self.catalog.scene
        check(uid in scene.actors and uid in scene.inventories, 'Brak edytowalnego ekwipunku.')
        actor = scene.read(uid)
        edits = self.instances.get(uid, {})
        return dict(**actor, items=self.item_guids(), stacks=edits.get('stacks', actor['fields']['stacks']),
                    changed='stacks' in edits)

    def detail(self, kind, key):
        row = self.rows[kind][key]
        detail = dict(row, kind=kind, key=key, edges=self.audit.graph(kind, key),
                      locations=self.locations.get(key, []))
        if row['source'] in self.catalog.origins:
            detail['source'] += ' • '+self.catalog.origins[row['source']]
        if kind in ('info', 'quest'):
            detail['textKeys'] = {value.lower(): value for tag in ('LogTopic', 'LogText', 'QuestDescription',
                                                                   'InfoScript_Texts')
                                  for value in row['data'].get(tag, '').split(';') if value}
        elif kind in ('item', 'npc'):
            detail['textKeys'] = {'fo_'+key: 'FO_'+row['name']}
        if kind in TEMPLATES:
            original = self.catalog.templates[kind, row.get('base', key)]
            t = Template(original)
            props = t.properties()
            if kind == 'treasure':
                props = {k: props[k] for k in RULES if k in props}
                detail['stacks'] = row['extra']['stacks'] if row.get('extra') else self.catalog.loot.get(row.get('base', key))
                detail['items'] = self.item_guids()
            detail['types'] = {k: v[1] for k, v in props.items()}
            detail['data'] = {**{k: v[0] for k, v in props.items()}, **row['data']}
            detail['guids'] = row.get('guids', list(map(str, t.guids)))
            detail['entity'] = t.entity
        return detail

    def change(self, kind, name, data, base='', create=False, guids=None, extra=None):
        check(kind in KINDS and isinstance(name, str), 'Nieznany rodzaj wpisu.')
        key = name.lower()
        original = self.catalog.rows[kind].get(key)
        previous = self.changes.get((kind, key))
        if create:
            check(not original and not previous, f'Nazwa {name} jest już zajęta.')
            check(IDENTIFIER.fullmatch(name) or (kind == 'text' and re.fullmatch(r'[\w. #()-]{1,200}', name)),
                  'Użyj liter ASCII, cyfr, łącznika i podkreślenia. Zacznij od litery lub _.')
            if kind in TEMPLATES:
                check(key not in self.catalog.objects and all(key not in self.rows[k] for k in TEMPLATES),
                      'Nazwa obiektu jest już zajęta.')
        else:
            check((original or previous) and (original or previous)['name'] == name, 'Nie można zmienić ID. Utwórz kopię.')
        row = dict(previous or original or dict(name=name, mod='', source='Projekt', new=True, path=''))
        if kind == 'text':
            check('=' not in name and not name.startswith(('[', ';')), 'Niepoprawny klucz tłumaczenia.')
            check(isinstance(data, list) and len(data) >= 20 and all(isinstance(s, str) and
                  not re.search(r'[;\r\n\0]', s) for s in data), 'W tłumaczeniu nie używaj średnika ani znaku nowego wiersza.')
            row['path'] = 'stringtable.ini'
        elif kind in ('quest', 'info'):
            check(isinstance(data, dict) and data.get('Name') == name and all(
                k and not re.search(r'[\r\n=\0]', k) and isinstance(v, str) and not re.search(r'[\r\n\0]', v)
                for k, v in data.items()), 'Sprawdź nazwę i format pól.')
            if kind == 'quest':
                for field in ('Type', 'ExperiencePoints', 'RunningTimeDays', 'RunningTimeHours'):
                    check(data.get(field, '0').isdigit(), f'{field} wymaga liczby całkowitej.')
            if not row['path']:
                row['path'] = f'G3_World_01/{name}_{kind}_G3_World_01.{kind}'
                check(not any(r['path'].lower() == row['path'].lower() for r in self.rows[kind].values()),
                      'Plik o tej nazwie już istnieje.')
            serialize(kind, data)
        else:
            if create:
                check((kind, base) in self.catalog.templates, 'Wybierz szablon z gry lub moda.')
                row.update(base=base, guids=guids or [str(uuid.uuid4()), str(uuid.uuid4())])
                check(len(row['guids']) == 2 and len(set(row['guids'])) == 2 and
                      all(str(uuid.UUID(g)) == g for g in row['guids']), 'Niepoprawne identyfikatory GUID.')
            t = Template(self.catalog.templates[kind, row.get('base', key)])
            props = t.properties()
            check(isinstance(data, dict) and data.keys() <= props.keys(), 'Niezgodne właściwości szablonu.')
            if kind == 'treasure':
                check(data.keys() <= set(RULES), 'Zmień zawartość w edytorze łupów.')
                lo, hi = (data.get(k, props[k][0]) for k in RULES[1:])
                check(0 <= lo <= hi, 'Sprawdź minimalną i maksymalną liczbę stosów.')
            data = {k: v for k, v in data.items() if v != props[k][0]}
            check(not any(isinstance(v, float) and props[k][2] != 'f' and not v.is_integer()
                          for k, v in data.items()), 'Wymagana liczba całkowita.')
            if extra is not None:
                row['extra'] = extra
            if kind == 'npc' and row.get('extra'):
                active = row['extra']['routines']['active']
                check(data.get('Routine', active) == active, 'Wybierz aktywną rutynę w oknie „Rutyny i patrole”.')
            t.edit(data, extra=row.get('extra'))
        row['data'] = data
        self.changes[kind, key] = row

    def save(self, meta, edits=(), revert=None, instances=None, moves=None, sculpt=None):
        validate_meta(meta)
        old_moves = self.moves
        old_sculpt = self.sculpt
        before, old_meta, prior = self.changes.copy(), self.meta, self.instances.copy()
        try:
            if revert:
                self.changes.pop(tuple(revert))
            for edit in edits:
                self.change(**edit)
            for uid, fields in (instances or {}).items():
                self.instance_change(uid, fields)
            if moves is not None:
                self.catalog.world.validate(moves)
                self.moves = moves
            if sculpt is not None:
                self.sculpt = terrain_edit.validate(sculpt)
            self.meta = meta
            self.refresh()
            self.projects.mkdir(exist_ok=True)
            path = self.projects/(meta['id']+'.json')
            check(not path.exists() or getattr(self, 'current', None) == path,
                  'Projekt już istnieje. Otwórz go lub wybierz inne ID.')
            if getattr(self,'current',None) == path:
                check(path.is_file() and path.read_bytes() == self.saved_project,
                      'Projekt zmieniono na dysku. W menu Projekt podaj nowy identyfikator, aby zapisać osobną wersję.')
            sources = self.world_sources()
            previous = getattr(self,'original_sources',{})
            content = dict(meta=meta, selected=self.catalog.selected, alternative=self.catalog.alternative,
                           instances=self.instances, moves=self.moves, sculpt=self.sculpt,
                           worldSources={p:previous.get(p,h) for p,h in sources.items()},
                           edits=[dict(kind=k, name=r['name'], data=r['data'], extra=r.get('extra'), create=r.get('new', False),
                                       guids=r.get('guids'), base=r.get('base', '')) for (k, _), r in self.changes.items()])
            raw = json.dumps(content, ensure_ascii=False, indent=2).encode('utf-8')
            temp = path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
            with temp.open('xb') as f:
                f.write(raw)
            temp.replace(path)
            self.current = path
            self.saved_project = raw
            self.original_sources = content['worldSources']
        except Exception:
            self.moves = old_moves
            self.sculpt = old_sculpt
            self.meta, self.changes, self.instances = old_meta, before, prior
            self.refresh()
            raise

    def instance_change(self, uid, updates):
        if updates is None:
            self.instances.pop(uid, None)
            return
        scene = self.catalog.scene
        check(uid in scene.actors, 'Nie znaleziono obiektu w tej wersji świata.')
        original = scene.read(uid)['fields']
        check(isinstance(updates, dict) and updates.keys() <= original.keys(), 'Błędne pola instancji.')
        merged = {**self.instances.get(uid, {}), **updates}
        delta = {k: v for k, v in merged.items() if v != original[k]}
        if delta:
            scene.validate(uid, delta)
            self.instances[uid] = delta
        else:
            self.instances.pop(uid, None)

    def opened(self, project):
        check(project in self.project_list(), 'Nie znaleziono projektu.')
        path = self.projects/(project+'.json')
        raw = path.read_bytes()
        content = json.loads(raw)
        studio = Studio(self.catalog.game, content['selected'], content['alternative'], self.projects)
        validate_meta(content['meta'])
        studio.meta = content['meta']
        for edit in content['edits']:
            studio.change(**edit)
        for uid, fields in content.get('instances', {}).items():
            studio.instance_change(uid, fields)
        studio.moves = content.get('moves', {})
        studio.sculpt = terrain_edit.validate(content.get('sculpt', []))
        studio.catalog.world.validate(studio.moves)
        studio.refresh()
        studio.current = path
        studio.saved_project = raw
        studio.original_sources = content.get('worldSources', {})
        return studio

    def world_sources(self):
        world, scene = self.catalog.world, self.catalog.scene
        paths = set(world.grouped()) | {scene.actors[uid][0] for uid in self.instances}
        sources = {}
        for path in sorted(paths):
            raw = world.layers[path].raw if path in world.layers else scene.files[path][0]
            sources[path] = hashlib.sha256(raw).hexdigest()
        if self.sculpt:
            sources.update(terrain_edit.sources(self.catalog, self.sculpt))
        return sources

    def package_report(self, files):
        sources = self.world_sources()
        previous = getattr(self, 'original_sources', {})
        warnings = [f'Zmieniona warstwa źródłowa · {path}' for path in sources
                    if path in previous and previous[path] != sources[path]]
        world = self.catalog.world
        if self.sculpt:
            warnings.append('Zmieniono grunt i kolizje. Sprawdź w grze przejścia NPC i wysokość fundamentów. Obiekty i sieć AI pozostają na swoich pozycjach.')
        for uid, move in self.moves.items():
            path, _, name, *_ = world.objects[move.get('copyOf', uid)]
            sector = re.search(r'_x(-?\d+)y0z(-?\d+)_cstat',path,re.I)
            x, _, z = move['xyz']
            if sector and max(abs(x-int(sector[1])),abs(z-int(sector[2]))) > 5000:
                warnings.append(f'{name} · poza sektorem wzorca przy X {x:g}, Z {z:g}. Model może znikać.')
        entries = [dict(name=name, size=len(raw),
                        paths=[row[0] for row in archive(raw)] if name.endswith(('.m0x','.n0x')) else [])
                   for name,raw in files.items()]
        return dict(project=self.meta['id'], alternative=self.catalog.alternative,
                    selected=self.catalog.selected, files=entries, worldSources=sources, warnings=warnings,
                    copies=sum('copyOf' in m for m in self.moves.values()), moves=len(self.moves),
                    releases=str(self.projects.parent/'Wydania'/self.meta['id']))

    def package(self):
        check(self.changes or self.instances or self.moves or self.sculpt, 'Projekt nie zawiera zmian.')
        validate_meta(self.meta)
        meta = {k: self.meta[k] for k in ('id', 'title', 'category', 'dependencies', 'incompatibles', 'authors')}
        check(meta['id'] not in meta['dependencies'] and not set(meta['dependencies']) & set(meta['incompatibles']),
              'Sprzeczne zależności w manifeście.')
        output = {'mod.json': json.dumps(meta, ensure_ascii=False, indent=2).encode('utf-8'),
                  'Readme/readme_pl.md': ('# '+meta['title']+'\n\n'+self.meta['description']+'\n').encode('utf-8')}
        bundles = defaultdict(dict)
        text = ['[LocAdmin_Strings]']
        registry = ['[TemplateList]']
        prefix = 'G3S_'+meta['id']
        folder = f'{prefix}/'
        for (kind, key), row in self.changes.items():
            fields = row['data']
            path = row['path']
            if kind == 'text':
                text.append(row['name']+'='+';'.join(fields))
            elif kind in ('quest', 'info'):
                bundles['Quests' if kind == 'quest' else 'Infos'][path] = serialize(kind, fields)
            else:
                t = Template(self.catalog.templates[kind, row.get('base', key)])
                clone = None
                if row.get('new'):
                    filename = prefix+'_'+row['name']+'.tple'
                    clone = row['name'], filename, row['guids']
                    path = folder+filename
                    registry.append('{'+row['guids'][0].upper()+'}:0='+filename)
                raw = t.edit(fields, clone, row.get('extra'))
                updated = Template(raw)
                check(updated.name == row['name'] and (not clone or updated.entity == row['name']), 'Błędny szablon.')
                bundles['Templates'][path] = raw
        if len(text) > 1:
            output['stringtable.ini'] = b'\xff\xfe'+('\r\n'.join(text)+'\r\n').encode('utf-16le')
        if len(registry) > 1:
            for ext in ('.lrtpl', '.lrtpldat'):
                check(ext in self.catalog.helpers, f'Brak pliku warstwy {ext}')
                bundles['Templates'][folder+prefix+ext] = self.catalog.helpers[ext]
            bundles['Templates'][folder+prefix+'.lrtpldatasc'] = ('\r\n'.join(registry)+'\r\n').encode('ascii')
        if self.instances or self.moves:
            bundles['Projects_compiled'] = dict(self.catalog.scene.export(self.instances, self.catalog.world))
        if self.sculpt:
            edited_cells = {op['cell'] for op in self.sculpt if op['mode'] == 'mesh'}
            if edited_cells:
                previous = getattr(self, 'original_sources', {})
                for path, digest in terrain_edit.sources(self.catalog, self.sculpt).items():
                    if Path(path).name.lower() in edited_cells:
                        check(path not in previous or previous[path] == digest,
                              'Zmieniona siatka źródłowa. Przywróć wersję z projektu · '+path)
            terrain_files = terrain_edit.export(self.catalog, self.sculpt)
            if terrain_files:
                bundles['_compiledMesh'] = terrain_files
            for action in self.sculpt:
                if action['mode'] == 'image':
                    from textures import database
                    material, image = database(self.catalog).custom(action)
                    bundles['_compiledMaterial'][action['name']] = material
                    bundles['_compiledImage']['level/'+Path(action['name']).stem+'.ximg'] = image
        for stem, files in bundles.items():
            raw = pack(files)
            check({e[0]: unpack(raw, e) for e in archive(raw)} == files, 'Niezgodność archiwum '+stem)
            suffix = 'n0x' if self.catalog.alternative and stem in ('Templates','Projects_compiled') else 'm0x'
            output[stem+'.'+suffix] = raw
        return output

    def export(self, versioned=False):
        files = self.package()
        game = self.catalog.game
        if versioned:
            check(hasattr(self, 'current') and self.current.is_file() and self.current.read_bytes() == self.saved_project,
                  'Zapisz projekt przed utworzeniem wydania. Jeśli zmienił się na dysku, użyj nowego ID.')
            report = self.package_report(files)
            root = Path(report['releases'])
            root.mkdir(parents=True, exist_ok=True)
            number = 1+max((int(p.name[1:]) for p in root.iterdir() if re.fullmatch(r'v\d+',p.name)), default=0)
            target = root/f'v{number:03}'
            target.mkdir()
            (target/'projekt.json').write_bytes(self.saved_project)
            report['sha256'] = {name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
            (target/'raport-wydania.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
        else:
            check(all(m['id'].lower() != self.meta['id'].lower() for m in discover(game).values()),
                  'Mod o tym ID już istnieje. Zbuduj lokalne wydanie lub zapisz projekt pod nowym ID.')
            target = game/'Mods'
        folder = target/('ZZ_G3S_'+self.meta['id'])
        folder.mkdir(exist_ok=False)
        # Write the manifest last so an interrupted export is not advertised as a working package.
        for name in sorted(files, key=lambda n: n == 'mod.json'):
            path = folder/name
            path.parent.mkdir(exist_ok=True)
            with path.open('xb') as f:
                f.write(files[name])
            check(path.read_bytes() == files[name], f'Błąd zapisu {name}')
        if not versioned:
            self.catalog.mods = discover(game)
        return dict(folder=str(folder), files=list(files))
