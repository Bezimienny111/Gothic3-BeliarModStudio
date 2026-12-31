"""Project state and non-destructive launcher export."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
import shutil
import uuid

from analysis_g3 import Audit, COLUMNS, commands, spawn_position
from catalog import Catalog, GAME, KINDS, discover
from formats import LANGS, Template, archive, check, pack, serialize, unpack
from native import template_nav
from inventory import RULES
import sculpt as terrain_edit
import navmesh
import native_navigation
import workbench
import profiles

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


QUERIES = ('state', 'detail', 'settings', 'conflicts', 'branch', 'supply', 'stock', 'simulate',
           'textures', 'texture-images', 'nature', 'prototype', 'world', 'ground', 'patch', 'region', 'route',
           'resources', 'diff', 'history', 'sectors', 'lighting', 'lighting-profile', 'sky', 'preview', 'delta', 'csv')


def query(s, path, args):
    if path == 'lighting-profile':
        from lighting import profile_audit,sector_trial
        if 'cells' in args or 'layer' in args:
            return sector_trial(s.catalog,args.get('cells'),args.get('layer'))
        return profile_audit(s.catalog)
    if path == 'sky':
        from lighting import sky_check
        return sky_check(s,args.get('xyz'))
    if path == 'lighting':
        from lighting import preview
        return preview(s,args.get('fullTiles'))
    if path == 'resources':
        return workbench.resources(s, **args)
    if path == 'preview':
        return workbench.preview(s, **args)
    if path == 'sectors':
        return s.catalog.summary()['sectors']
    if path == 'diff':
        return workbench.compare_projects(s, **args)
    if path == 'history':
        return workbench.versions(s)
    if path == 'delta':
        return workbench.changes(s)
    if path == 'csv':
        return workbench.translations(s, **args)
    if path == 'state':
        return s.state()
    if path == 'detail':
        return s.detail(**args)
    if path == 'settings':
        return s.settings(**args)
    if path == 'conflicts':
        return s.catalog.overlaps
    if path == 'branch':
        return s.branch(**args)
    if path == 'supply':
        return s.audit.supply(**args)
    if path == 'stock':
        return s.stock(**args)
    if path == 'simulate':
        from simulation import simulate
        return simulate(s, **args)
    if path in ('textures', 'texture-images'):
        from textures import database
        db = database(s.catalog)
        return db.index() if path == 'textures' else db.previews(**args)
    if path == 'nature':
        return s.catalog.world.nature(**args)
    if path == 'prototype':
        from meshes import describe, MeshLibrary
        if not hasattr(s.catalog, 'meshes'):
            s.catalog.meshes = MeshLibrary(s.catalog)
        item = describe(s.catalog.world, args['uid'])
        check(item['copyable'], 'Ten obiekt nie jest dostępny do kopiowania.')
        return dict(item=item, mesh=s.catalog.meshes.get(item['model']))
    if path in ('world', 'ground', 'patch', 'region'):
        from terrain import terrain
        surface = terrain(s.catalog.game/'Data')
        if path == 'region':
            from meshes import region
            return region(s.catalog, surface, **args)
        if path == 'ground':
            return surface.ground(**args)
        if path == 'patch':
            return surface.patch(**args)
        return s.world()
    if path == 'route':
        circles = args.get('circles') is True
        clearance = args.get('clearanceCm',0)
        check(navmesh.number(clearance,0,120) and (circles or not clearance),
              'NegCircle · wymagany odstęp 0–120 cm przy włączonym omijaniu przeszkód.')
        height = s.nav_plan.get('height',180)
        if args.get('compare'):
            output = native_navigation.compile_project(s)[1]
            return native_navigation.compare_route(s.catalog.navigation,output,args['start'],args['end'],circles,height,clearance)
        return s.catalog.navigation.route(args['start'],args['end'],circles,height,clearance)
    raise ValueError('Unknown query.')


class Studio:
    def __init__(self, game=GAME, selected=(), alternative=False, projects=PROJECTS, progress=None, preset=''):
        self.catalog = Catalog(game, selected, alternative, progress, preset)
        self.signature = self.catalog.signature
        self.snapshot = self.catalog.snapshot
        self.profile, self.adanos, self.test_profile = '', '', False
        self.baselines = {}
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
        self.nav_plan = navmesh.defaults()
        if progress:
            progress('Sprawdzanie powiązań i zadań')
        self.refresh()

    def refresh(self):
        self.rows = {k: v.copy() for k, v in self.catalog.rows.items()}
        for (kind, key), row in self.changes.items():
            self.rows[kind][key] = row
        self.locations = self.catalog.world.sync(self.moves, self.catalog.locations)
        self.audit = Audit(self.catalog, self.rows, self.meta['language'], self.instances, self.locations)
        lang = self.meta['language']
        if lang not in self.baselines:
            base = self.audit
            if self.changes or self.moves or self.instances:
                base = Audit(self.catalog, self.catalog.rows, lang, {}, self.catalog.locations)
            self.baselines[lang] = {tuple(issue) for issue in base.issues}
        self.baseline = self.baselines[lang]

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
                    sectors=self.catalog.sectors.by_file,
                    locations=self.locations, spawns=spawns, zones=list(net.zones.values()),
                    exclusions=[p for polygons in net.exclusions.values() for p in polygons],
                    unassignedBlocks=len(net.blocks)-sum(map(len,net.exclusions.values())),
                    paths=[line for a, links in net.neighbors.items() for b, line, _ in links if a < b])

    def summaries(self, kind):
        column = 2*LANGS.index(self.meta['language'])
        summary = []
        for key, row in self.rows[kind].items():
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
        return summary

    def state(self):
        result = {kind:self.summaries(kind) for kind in self.rows}
        return dict(**self.catalog.summary(), rows=result, issues=self.audit.issues, meta=self.meta,
                    delta=workbench.changes(self), profile=self.profile, adanos=self.adanos,
                    testProfile=self.test_profile, saved=hasattr(self,'current'),
                    sourceChanged=self.signature!=self.catalog.signature, sourceDiff=workbench.source_diff(self),
                    history=workbench.versions(self),
                    draft=workbench.draft(self,'status'),
                    projects=self.project_list(), count=len(self.changes)+len(self.instances.keys() | self.moves.keys())+len(self.sculpt)
                        +int(navmesh.native_changes(self.nav_plan)),
                    sculpt=self.sculpt, navPlan=self.nav_plan,
                    moves=self.moves, movedFiles=list(self.catalog.world.grouped()),
                    movedFurniture=any(self.catalog.world.objects[uid][5] in ('prop','container')
                                       for uid in self.moves if uid in self.catalog.world.objects),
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

    def routine_points(self):
        points = self.catalog.scene.points.copy()
        for uid,move in self.moves.items():
            source = self.catalog.world.objects[move.get('copyOf',uid)]
            if source[5]=='point':
                points[uid] = [source[2],move['xyz']]
        return points

    def validate_point_changes(self,moves):
        world,scene = self.catalog.world,self.catalog.scene
        copied = {uid for uid,move in self.moves.items() if 'copyOf' in move
                  and world.objects[move['copyOf']][5]=='point'}
        for uid,move in moves.items():
            if 'copyOf' in move:
                check(uid not in scene.points and uid not in scene.actors,'GUID kopii już istnieje w świecie. · '+uid)
                if world.objects[move['copyOf']][5]=='point':
                    copied.discard(uid)
        if copied:
            specs = [*self.instances.values(),*(row.get('extra') or {} for row in self.changes.values())]
            for spec in specs:
                for row in spec.get('routines',{}).get('rows',[]):
                    check(copied.isdisjoint(row[1:]),'Przed wycofaniem kopii zmień punkt rutyny · '+row[0])

    def settings(self, kind, key):
        scene = self.catalog.scene
        actors = []
        for uid in scene.by_name.get(key, []):
            actor = scene.read(uid)
            actor['fields'].update(self.instances.get(uid, {}))
            actors.append(actor)
        result = dict(actors=actors, points=self.routine_points(),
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
                      locations=self.locations.get(key, []), inactive=self.catalog.inactive.get(key, []))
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

    def save(self, meta, edits=(), revert=None, instances=None, moves=None, sculpt=None, navPlan=None, rebind=False):
        validate_meta(meta)
        if rebind:
            check(meta['id'].lower()!=self.meta['id'].lower(), 'Choose a new project ID.')
        old_moves = self.moves
        old_sculpt = self.sculpt
        old_nav_plan = self.nav_plan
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
                self.validate_point_changes(moves)
                self.moves = moves
            if sculpt is not None:
                self.sculpt = terrain_edit.validate(sculpt)
            if navPlan is not None:
                self.nav_plan = navmesh.validate(navPlan)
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
            if rebind:
                check(all(previous.get(p,h)==h for p,h in sources.items()), 'World layers changed.')
            content = dict(meta=meta, selected=self.catalog.selected, alternative=self.catalog.alternative,
                           signature=self.catalog.signature if rebind else self.signature,
                           sourceFiles=self.catalog.snapshot if rebind else self.snapshot,
                           preset=self.catalog.preset, profile=self.profile,
                           selectedIds=[self.catalog.mods[k]['id'] for k in self.catalog.selected],
                           instances=self.instances, moves=self.moves, sculpt=self.sculpt, navPlan=self.nav_plan,
                           worldSources={p:previous.get(p,h) for p,h in sources.items()},
                           edits=[dict(kind=k, name=r['name'], data=r['data'], extra=r.get('extra'), create=r.get('new', False),
                                       guids=r.get('guids'), base=r.get('base', '')) for (k, _), r in self.changes.items()])
            raw = json.dumps(content, ensure_ascii=False, indent=2).encode('utf-8')
            if path.exists() and raw != self.saved_project:
                workbench.archive_version(self,path)
            profiles.atomic(path,raw)
            self.current = path
            self.saved_project = raw
            self.signature,self.snapshot = content['signature'],content['sourceFiles']
            self.original_sources = content['worldSources']
        except Exception:
            self.moves = old_moves
            self.sculpt = old_sculpt
            self.nav_plan = old_nav_plan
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

    def opened(self, project, version='', new_id='', progress=None):
        if version:
            check(project == self.meta['id'] and version in workbench.versions(self), 'Invalid version.')
            check(new_id.casefold()!=project.casefold(), 'Choose a new ID.')
        other = self.from_project(project, self.catalog.game, self.projects, progress, version)
        other.profile, other.adanos, other.test_profile = self.profile, self.adanos, self.test_profile
        if version:
            other.save(dict(other.meta,id=new_id))
        return other

    @classmethod
    def from_project(cls, project, game=GAME, projects=PROJECTS, progress=None, version=''):
        check(project in (p.stem for p in projects.glob('*.json')), 'Nie znaleziono projektu.')
        path = projects/(project+'.json')
        if version:
            check(re.fullmatch(r'\d{8}-\d{6}-\d{6}',version), 'Invalid version.')
            path = projects.parent/'Historia'/project/(version+'.json')
        raw = path.read_bytes()
        content = json.loads(raw)
        validate_meta(content['meta'])
        selected = content['selected']
        if content.get('selectedIds'):
            mods = discover(game)
            selected = profiles.resolve(mods,ids=content['selectedIds'])['selected']
        studio = cls(game, selected, content['alternative'], projects, progress, content.get('preset',''))
        studio.signature = content.get('signature',studio.signature)
        studio.snapshot = content.get('sourceFiles',studio.snapshot)
        studio.meta = content['meta']
        for edit in content['edits']:
            studio.change(**edit)
        for uid, fields in content.get('instances', {}).items():
            studio.instance_change(uid, fields)
        studio.moves = content.get('moves', {})
        studio.sculpt = terrain_edit.validate(content.get('sculpt', []))
        studio.nav_plan = navmesh.validate(content.get('navPlan', navmesh.defaults()))
        studio.catalog.world.validate(studio.moves,content.get('worldSources'))
        studio.validate_point_changes(studio.moves)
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
        if self.nav_plan.get('native'):
            net = self.catalog.navigation
            check(net.map_file,'Missing NavigationMap.xnav.')
            name,raw = net.map_file
            sources[name] = hashlib.sha256(raw).hexdigest()
            for path in sorted(set(net.owners.values())):
                raw = net.layers[path]
                sources[path] = hashlib.sha256(raw).hexdigest()
        return sources

    def package_report(self, files):
        sources = self.world_sources()
        previous = getattr(self, 'original_sources', {})
        warnings = [f'Zmieniona warstwa źródłowa · {path}' for path in sources
                    if path in previous and previous[path] != sources[path]]
        report = workbench.preflight(self,files,sources)
        report['errors'].extend(warnings)
        warnings = report.pop('notices')
        world = self.catalog.world
        if self.sculpt:
            warnings.append('Zmieniono grunt i kolizje. Sprawdź w grze przejścia NPC i wysokość fundamentów.')
        if self.nav_plan.get('native'):
            nav = native_navigation.compile_project(self)[0]
            report['navigation'] = nav
            if nav.get('connections') and not nav['assignObstacles']:
                warnings.append('XNAV · Nowe połączenia pomijają istniejące przeszkody kołowe. Włącz „Obiekty i pnie drzew”.')
            if nav.get('paths') and not nav['assignObstacles']:
                warnings.append('XNAV · Po zmianie wysokości ścieżek pozostaną stare przypisania przeszkód. Włącz „Obiekty i pnie drzew”.')
            for row in nav.get('circles',[]):
                if row.get('preservedAreas'):
                    warnings.append('XNAV · NegCircle · Przed edycją XNAV różnił się od obliczeń. Zachowano zapis. Sprawdź trasę w obu kierunkach. · '+row['uid'])
                if 'addedAreas' in row and not row.get('name'):
                    warnings.append('XNAV · NegCircle · Brak dopasowania obiektu w edytorze. Sprawdź poziom przejścia i warstwy świata. · '+row['uid'])
                if not row['areas']:
                    warnings.append('XNAV · NegCircle · brak strefy lub ścieżki. Sprawdź położenie i wysokość obiektu. · '+row['uid'])
            for i,link in enumerate(nav.get('connections',[]),1):
                landing = link.get('landing')
                if landing and min(landing['marginCm'],landing.get('rawMarginCm',10))<10:
                    x,z = landing['rawEdgeXZ'] if landing.get('rawMarginCm',10)<landing['marginCm'] else landing['zoneXZ']
                    reason = ('Zapas nowej strefy poniżej 10 cm. Odsuń B od krawędzi siatki.' if landing['covered']
                              else 'Nowa strefa wychodzi poza Recast. Sprawdź piętro i przesuń B na dostępny teren.')
                    warnings.append(f'A–B #{i} · XZ {x} / {z} cm · {reason}')
                for side,point in link.get('offMeshCm',{}).items():
                    section = {'path':'Ścieżka','junction':'Przejście między ścieżkami'}.get(side,side)
                    xyz = ' / '.join(map(str,point))
                    detail = link.get('offMeshDetails',{}).get(side,{})
                    if detail.get('reason')=='height':
                        reason = (f"Recast Y {detail['surfaceYcm']} cm · ΔY {detail['deltaYcm']} cm · "
                                  f"limit {detail['limitCm']:g} cm · "
                                  "Sprawdź piętro. Na stoku dodaj punkt pośredni przy zmianie nachylenia.")
                    elif detail.get('reason')=='outsideXZ':
                        reason = 'Brak powierzchni Recast w tym XZ. Sprawdź obrys przeszkody i odsuń trasę od krawędzi.'
                    else:
                        reason = 'Poza siatką Recast. Sprawdź przeszkodę lub przesuń punkt wewnątrz strefy.'
                    warnings.append(f'A–B #{i} · {section} · XYZ {xyz} cm · {reason}')
                for side,offset in link['approachOffsetCm'].items():
                    if offset>10:
                        warnings.append(f'A–B #{i} · {side} · {offset} cm · '
                                        'Dojście w strefie różni się od Recast. Sprawdź przeszkody lub przesuń punkt.')
            for row in nav.get('routeChecks',[]):
                for direction,label in (('forward','Tam'),('reverse','Powrót')):
                    run = row[direction]
                    if not run.get('usesPlan') or any(run.get('gaps',[])) or run.get('blockedEnds'):
                        warnings.append(f"XNAV #{row['firstLink']}–{row['lastLink']} · {label} · "
                                        'Sprawdź trasę w pełnej sieci. Porównaj wybrane ścieżki i końce połączeń.')
                    trial = row.get('withCircles',{}).get(direction)
                    if trial and (not trial.get('usesPlan') or any(trial.get('gaps',[])) or trial.get('blockedEnds')):
                        reason = trial.get('error') or 'Porównaj trasę z przeszkodami kołowymi i bez nich.'
                        warnings.append(f"XNAV #{row['firstLink']}–{row['lastLink']} · {label} · NegCircle · {reason}")
                    clearance = row.get('withClearance')
                    if clearance and clearance[direction]['lostPlan']:
                        warnings.append(f"XNAV #{row['firstLink']}–{row['lastLink']} · {label} · NegCircle +{clearance['clearanceCm']} cm · "
                                        'Po dodaniu promienia NPC symulacja nie prowadzi już planowaną trasą. Odsuń przeszkodę lub ścieżkę i sprawdź oba kierunki.')
                    if clearance and (point:=clearance[direction].get('surface',{}).get('offMeshCm')):
                        xyz = ' / '.join(map(str,point))
                        warnings.append(f"XNAV #{row['firstLink']}–{row['lastLink']} · {label} · NegCircle +{clearance['clearanceCm']} cm · XYZ {xyz} cm · "
                                        'Trasa z odstępem wychodzi poza Recast. Sprawdź obejście i wysokość ścieżki.')
            if nav['interrupted']:
                warnings.append('Sprawdź ścieżki przecinające utracone przejścia · '+', '.join(nav['interrupted']))
            if nav.get('inconsistent'):
                warnings.append('Pominięto korektę wysokości ścieżek. Porównaj końce w .node i XNAV · '
                                +', '.join(nav['inconsistent']))
            if nav['missing']:
                warnings.append('XNAV · niewczytane modele przeszkód · '+str(nav['missing']))
            if not nav['files']:
                warnings.append('XNAV · brak zmian w obsługiwanych strefach i ścieżkach.')
        elif self.sculpt:
            warnings.append('Sieć AI gry pozostaje bez zmian.')
        for path in sorted(sources):
            if profiles.is_cstat(path) and not path.lower().endswith('_cstat.node'):
                warnings.append('Zmiana dotyczy tylko tego wariantu sektora. Po zmianie kontroli nad miastem '
                                'sprawdź pozostałe warianty. · '+Path(path).name)
        for uid, move in self.moves.items():
            path, _, name, *_ = world.objects[move.get('copyOf', uid)]
            sector = re.search(r'_x(-?\d+)y0z(-?\d+)_cstat',path,re.I)
            x, _, z = move['xyz']
            if sector and max(abs(x-int(sector[1])),abs(z-int(sector[2]))) > 5000:
                warnings.append(f'{name} · poza sektorem wzorca przy X {x:g}, Z {z:g}. Model może znikać.')
        entries = [dict(name=name, size=len(raw),
                        paths=[row[0] for row in archive(raw)] if name.endswith(('.m0x','.n0x')) else [])
                   for name,raw in files.items()]
        return dict(**report, project=self.meta['id'], alternative=self.catalog.alternative,
                    selected=self.catalog.selected, files=entries, worldSources=sources, warnings=warnings,
                    copies=sum('copyOf' in m for m in self.moves.values()), moves=len(self.moves),
                    releases=str(self.projects.parent/'Wydania'/self.meta['id']))

    def package(self):
        check(self.changes or self.instances or self.moves or self.sculpt or
              navmesh.native_changes(self.nav_plan), 'Projekt nie zawiera zmian.')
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
        if self.nav_plan.get('native'):
            nav,native_files = native_navigation.compile_project(self)
            if native_files:
                occupied = {path.replace('\\','/').casefold() for path in bundles['Projects_compiled']}
                for path in native_files:
                    check(path.replace('\\','/').casefold() not in occupied,
                          'Konflikt edycji obiektów i nawigacji w tej samej warstwie. · '+path)
                bundles['Projects_compiled'].update(native_files)
            elif not (self.changes or self.instances or self.moves or self.sculpt):
                check(not nav['interrupted'],
                      'XNAV · maska przecina ścieżkę poza obsługiwaną blokadą. Sprawdź przebieg i końce w .node i XNAV · '
                      +', '.join(nav['interrupted']))
                raise ValueError('XNAV · maska nie zmieniła dostępnego terenu w strefach gry.')
        if self.sculpt:
            terrain_files = terrain_edit.export(self.catalog, self.sculpt, getattr(self,'original_sources',None))
            if terrain_files:
                bundles['_compiledMesh'] = terrain_files
                from terrain_checks import edited_lightmaps
                lighting = edited_lightmaps(self.catalog, self.sculpt, terrain_files)
                if lighting:
                    bundles['Lightmaps'] = lighting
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
        check(hasattr(self,'current'), 'Zapisz projekt przed eksportem.')
        files = self.package()
        game = self.catalog.game
        report = self.package_report(files)
        check(not report['errors'], '\n'.join(report['errors']))
        required = sum(map(len,files.values()))
        if versioned:
            required += len(self.saved_project)+len(json.dumps(report,ensure_ascii=False,indent=2).encode())
        check(shutil.disk_usage(self.projects if versioned else game).free>required, 'Za mało miejsca na dysku.')
        if versioned:
            root = Path(report['releases'])
            root.mkdir(parents=True, exist_ok=True)
            number = 1+max((int(p.name[1:]) for p in root.iterdir() if re.fullmatch(r'v\d+',p.name)), default=0)
            target = root/f'v{number:03}'
            target.mkdir()
            (target/'projekt.json').write_bytes(self.saved_project)
            report['sha256'] = {name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
            (target/'raport-wydania.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
        else:
            check(not report['occupied'],
                  'Mod o tym ID już istnieje. Zbuduj lokalne wydanie lub zapisz projekt pod nowym ID.')
            target = game/'Mods'
            target.mkdir(exist_ok=True)
        folder = target/('ZZ_G3S_'+self.meta['id'])
        staging = target/('.beliar-'+uuid.uuid4().hex)
        staging.mkdir()
        # A partial export must not occupy the final launcher path.
        for name in sorted(files, key=lambda n: n == 'mod.json'):
            path = staging/name
            path.parent.mkdir(exist_ok=True)
            with path.open('xb') as f:
                f.write(files[name])
            check(path.read_bytes() == files[name], f'Błąd zapisu {name}')
        check(not folder.exists(), 'Folder docelowy jest zajęty.')
        staging.rename(folder)
        if not versioned:
            self.catalog.mods = discover(game)
        return dict(folder=str(folder), files=list(files))
