"""Static checks. Absence of a placement is not evidence that an item cannot drop."""
from collections import defaultdict
from itertools import zip_longest
from graphlib import TopologicalSorter, CycleError
from catalog import blank
from formats import LANGS

COLUMNS = ['InfoScript_'+key for key in ('Commands', 'Entities1', 'Entities2', 'IDs1', 'IDs2', 'Texts')]
QUEST_ACTIONS = {'runquest', 'openquest', 'closequest', 'succeedquest', 'failquest', 'addquestlog'}


def parts(value):
    return [s.strip().lower() for s in value.split(';') if s.strip()]


def commands(data):
    for line in zip_longest(*(data.get(k, '').split(';') for k in COLUMNS), fillvalue=''):
        yield tuple(x.strip().lower() for x in line)


def spawn_position(arg):
    if arg.startswith('wposg='):
        try:
            xyz = [float(v) for v in arg[6:].split('#')[0].split('/')]
        except ValueError:
            return None
        if len(xyz) == 3 and all(abs(v) < 1000000 for v in xyz):
            return xyz


def cycles(edges):
    remaining = dict(edges)
    while remaining:
        try:
            TopologicalSorter(remaining).prepare()
            break
        except CycleError as exc:
            chain = exc.args[1]
            yield chain
            remaining.pop(chain[0])


class Audit:
    def __init__(self, catalog, rows, language, instances=None, locations=None):
        self.inactive = getattr(catalog,'inactive',{})
        self.sector_layers = catalog.sectors.by_file if hasattr(catalog,'sectors') else {}
        self.rows = rows
        self.lang = language
        self.column = 2*LANGS.index(language)
        self.issues = []
        self.edges = defaultdict(list)
        self.locations = catalog.locations if locations is None else locations
        self.sources = defaultdict(set)
        self.loot = defaultdict(lambda: defaultdict(int))
        self.fixed = defaultdict(lambda: defaultdict(int))
        self.holders = defaultdict(dict)
        self.available_sets = set()
        self.distribution = {}
        self.inventories = catalog.scene.inventories
        self.editable = catalog.scene.actors.keys()
        self.grants = defaultdict(list)
        self.inventory(catalog, instances or {})
        self.events = defaultdict(set)
        self.quest_infos = defaultdict(set)
        self.prerequisites = {}
        self.parents = {}
        self.conditions = defaultdict(set)
        self.objects = catalog.objects | rows['item'].keys() | rows['npc'].keys() | self.locations.keys()
        for kind, key, a, b in catalog.duplicates:
            if key in rows[kind]:
                self.warn((kind, key), f'Powtórzona nazwa • {a} / {b}')
        for key, row in rows['text'].items():
            if blank(row['data'][self.column]):
                self.warn(('text', key), f'Brak tłumaczenia • {language}')
        for key, row in rows['info'].items():
            for slot, (cmd, source, target, arg, amount, _) in enumerate(commands(row['data'])):
                if cmd == 'end':
                    break
                to_player = target in ('player', 'pc_hero') or (cmd == 'create' and source in ('player', 'pc_hero'))
                if cmd == 'spawn' or (cmd in ('give', 'create') and to_player):
                    self.grants[arg].append((key, slot, cmd, amount))
                    self.sources[arg].add(key)
                if cmd == 'setgameevent':
                    self.events[arg].add(key)
        for key, row in rows['info'].items():
            self.info(key, row['data'])
        for key, row in rows['quest'].items():
            self.quest(key, row['data'])
        for kind in ('item', 'npc'):
            for key, row in rows[kind].items():
                node = kind, key
                self.translation(node, 'fo_'+key)
                if row.get('new') and not self.sources[key] and not self.has_world_source(key):
                    self.warn(node, 'Brak znanego źródła w świecie. Dodaj Spawn lub przekazanie przedmiotu.')
                data = row['data']
                for stat in ['Level', 'ManaPoints', 'HitPoints', 'StaminaPoints']:
                    if stat in data and stat+'Max' in data and data[stat] > data[stat+'Max']:
                        self.warn(node, f'{stat} przekracza {stat}Max.')
        for kind, graph in [('quest', self.prerequisites), ('info', self.parents)]:
            for chain in cycles(graph):
                for key in chain[:-1]:
                    self.error((kind, key), 'Pętla zależności • '+' → '.join(chain))
        for chain in cycles(self.conditions):
            for key in chain[:-1]:
                self.warn(('info', key), 'Możliwa pętla zdarzeń • '+' → '.join(chain))
        self.issues.sort(key=lambda i: i[0])

    def inventory(self, catalog, instances):
        items = {guid: k for k, guid in catalog.item_guids.items()}
        items.update({row['guids'][1]: k for k, row in self.rows['item'].items() if row.get('new')})
        for key, row in self.rows['treasure'].items():
            self.distribution[key] = row['data'].get('TreasureDistribution', catalog.distribution.get(row.get('base', key)))
            groups = row.get('extra', {}).get('stacks', catalog.loot.get(row.get('base', key)))
            for stack in groups or ():
                item = items.get(stack['guid'])
                if not item:
                    self.warn(('treasure', key), 'Przedmiot poza indeksem • '+stack['guid'])
                elif stack['amount'] > 0:
                    self.loot[item][key] += stack['amount']
                    self.link(('treasure', key), ('item', item), f"możliwy łup × {stack['amount']}")

        def link_set(key, group, label):
            self.link(('npc', key), ('treasure', group), label)
            if group not in self.rows['treasure']:
                self.warn(('npc', key), f'Nie odnaleziono zestawu • {group}')

        def sets(fields):
            return {v.lower() for k, v in fields.items() if k.startswith('TreasureSet') and v}

        for key, row in self.rows['npc'].items():
            for group in sets({**catalog.equipment.get(row.get('base', key), {}), **row['data']}):
                link_set(key, group, 'szablon')
        seen = set()
        missing = 0
        for uid, (name, _, _, _, original, stacks) in self.inventories.items():
            key = name.lower()
            fields = {**original, **instances.get(uid, {})}
            for group in sets(fields):
                trade = self.distribution.get(group) in (4, 5)
                enabled = fields.get('TradeEnabled') if trade else True
                self.holders[group][uid] = enabled
                if enabled:
                    self.available_sets.add(group)
                if key in self.rows['npc'] and (key, group) not in seen:
                    seen.add((key, group))
                    link_set(key, group, 'instancja')
            for stack in fields.get('stacks', stacks):
                item = items.get(stack['guid'])
                if not item:
                    missing += 1
                elif stack['amount'] > 0:
                    self.fixed[item][uid] += stack['amount']
                    if key in self.rows['npc']:
                        self.link(('npc', key), ('item', item), 'ekwipunek w świecie')
        self.unknown_stacks = missing

    def has_world_source(self, item):
        return bool(self.locations.get(item) or self.fixed.get(item)
                    or any(group in self.available_sets for group in self.loot.get(item, ())))

    def warn(self, node, text):
        self.issues.append(['warn', *node, text])

    def error(self, node, text):
        self.issues.append(['error', *node, text])

    def link(self, start, end, relation):
        edge = start, end, relation
        self.edges[start].append(edge)
        self.edges[end].append(edge)

    def translation(self, node, name):
        if not name:
            return
        key = name.lower()
        row = self.rows['text'].get(key)
        if not row or blank(row['data'][self.column]):
            self.warn(node, f'Brak tekstu {self.lang} • {name}')
        self.link(node, ('text', key), 'tekst')

    def need(self, node, key, item, relation):
        kind = 'item' if item or key in self.rows['item'] else 'npc'
        target = kind, key
        self.link(target, node, relation)
        if key not in self.objects or (item and key not in self.rows['item'] and key not in self.locations):
            if item:
                self.error(node, f'Brak wymaganego przedmiotu • {key}')
            else:
                self.warn(node, f'Nie rozpoznano obiektu, strefy lub aliasu • {key}')
        elif not self.locations.get(key) and not self.fixed.get(key) and not self.sources[key] and key not in ('pc_hero', 'world_mcp'):
            if self.inactive.get(key):
                self.warn(node, f'{key} • wykryto w wyłączonej warstwie. Sprawdź sektor i alternatywne źródła.')
            elif self.has_world_source(key):
                self.warn(node, f'{key} • możliwe źródło w zestawie. Sprawdź losowanie i dostępność.')
            elif self.loot[key]:
                self.warn(node, f'{key} • brak potwierdzonego posiadacza zestawu z dostępnym łupem lub aktywnym handlem.')
            else:
                self.warn(node, f'Nie potwierdzono wystąpienia • {key} (sprawdź łup, handel lub skrypt)')
        elif node[0] == 'info' and self.sources[key] == {node[1]} and not self.has_world_source(key):
            self.warn(node, f'Jedyne znane źródło {key} jest w tym samym dialogu.')

    def info(self, key, data):
        node = 'info', key
        owner = data.get('Owner', '').lower()
        if owner:
            self.need(node, owner, False, 'rozmówca')
        else:
            self.warn(node, 'Brak właściciela dialogu.')
        parent = data.get('Parent', '').lower()
        if parent:
            self.parents[key] = [parent]
            self.link(('info', parent), node, 'nadrzędny')
            if parent not in self.rows['info']:
                self.error(node, f'Brak dialogu nadrzędnego • {parent}')
        q = data.get('Quest', '').lower()
        if q:
            self.quest_info(node, q, 'warunek '+data.get('ConditionType', ''))
        required = set(parts(data.get('CondPlayerKnows', '')))
        forbidden = set(parts(data.get('CondPlayerKnowsNot', '')))
        for flag in required & forbidden:
            self.error(node, f'Sprzeczne wymagania zdarzenia • {flag}')
        for flag in required:
            sources = self.events[flag]
            if not sources or sources == {key}:
                self.warn(node, f'Brak zewnętrznego SetGameEvent • {flag}')
            if len(sources) == 1 and key not in sources:
                self.conditions[key].update(sources)
            for other in sources:
                self.link(('info', other), node, 'zdarzenie '+flag)
        amounts = parts(data.get('CondItemAmounts', ''))
        items = parts(data.get('CondItems', ''))
        if len(items) != len(amounts):
            self.warn(node, 'Różne długości CondItems i CondItemAmounts.')
        for i, obj in enumerate(items):
            if amounts[i:i+1] != ['0']:
                self.need(node, obj, True, 'warunek')
        for obj in parts(data.get('CondWearsItem', '')):
            self.need(node, obj, True, 'założone')
        n = len(data.get(COLUMNS[0], '').split(';'))
        if any(data.get(k) and len(data[k].split(';')) != n for k in COLUMNS[1:]):
            self.warn(node, 'Nierówne kolumny poleceń InfoScript.')
        for cmd, source, target, arg, amount, text in commands(data):
            if cmd in QUEST_ACTIONS:
                self.quest_info(node, arg, cmd)
            if cmd in ('spawn', 'give', 'create', 'erase'):
                if not arg or arg not in self.objects:
                    self.warn(node, f'{cmd} • nie znaleziono szablonu {arg}')
                kind = 'item' if arg in self.rows['item'] else 'npc'
                if arg:
                    self.link(node, (kind, arg), cmd)
                if cmd == 'spawn' and not amount and not source:
                    self.warn(node, f'Brak miejsca Spawn • {arg}')
                if cmd == 'give' and (not amount.isdigit() or int(amount) < 1):
                    self.warn(node, f'Sprawdź liczbę sztuk • {arg}')
            if cmd == 'say' and not text:
                self.warn(node, 'Wypowiedź Say bez klucza tekstu.')
            if text:
                self.translation(node, text)

    def quest_info(self, node, q, action):
        self.quest_infos[q].add(node[1])
        if q not in self.rows['quest']:
            self.error(node, f'Brak zadania • {q}')
        if action.startswith('warunek'):
            self.link(('quest', q), node, action)
        else:
            self.link(node, ('quest', q), action)

    def quest(self, key, data):
        node = 'quest', key
        if not data.get('LogTopic'):
            self.warn(node, 'Brak tytułu w dzienniku.')
        for field in ('LogTopic', 'QuestDescription', 'LogText'):
            self.translation(node, data.get(field))
        self.prerequisites[key] = parts(data.get('FinishedQuests', ''))
        for other in self.prerequisites[key]:
            self.link(('quest', other), node, 'ukończ')
            if other not in self.rows['quest']:
                self.error(node, f'Brak poprzedniego zadania • {other}')
        for obj in parts(data.get('DestinationEntity', '')):
            self.need(node, obj, False, 'cel')
        objects = parts(data.get('DeliveryEntities', ''))
        amounts = parts(data.get('DeliveryAmounts', ''))
        delivery = data.get('Type') in ('0', '11')
        if delivery and (not objects or not data.get('DestinationEntity')):
            self.error(node, 'Dostawa bez przedmiotu lub odbiorcy.')
        if (delivery or amounts) and (len(objects) != len(amounts) or
                any(not x.isdigit() or int(x) < 1 for x in amounts)):
            self.error(node, 'Sprawdź liczbę i dodatnie ilości obiektów dostawy.')
        required = defaultdict(int)
        for i, obj in enumerate(objects):
            count = amounts[i] if i < len(amounts) else ''
            self.need(node, obj, delivery, f'wymaga {count}')
            if delivery and count.isdigit():
                required[obj] += int(count)
            if self.sources[obj] and not self.has_world_source(obj) and all(
                    self.source_lock(src, obj, key) for src in self.sources[obj]):
                self.warn(node, f'{obj} • wszystkie znane źródła dialogowe wymagają przedmiotu lub oddania zadania. Sprawdź źródła.')
        for obj, needed in required.items():
            if self.locations.get(obj) or self.available_sets.intersection(self.loot.get(obj, ())):
                continue
            known = sum(self.fixed.get(obj, {}).values())
            for dialog, _, cmd, amount in self.grants.get(obj, ()):
                if self.source_lock(dialog, obj, key):
                    continue
                if cmd == 'spawn' or (cmd == 'create' and not amount.isdigit()):
                    break
                if amount.isdigit():
                    known += int(amount)
            else:
                if known < needed and (known or self.grants.get(obj)):
                    self.warn(node, f'{obj} • {known} z {needed} sztuk w ekwipunkach i jednorazowych przekazaniach przed oddaniem. Sprawdź pozostałe źródła.')
        if not self.quest_infos[key]:
            self.warn(node, 'Brak powiązanego dialogu lub komendy uruchamiającej.')
        elif not any(self.rows['info'][i]['data'].get('ConditionType') == '6'
                     or any(cmd in ('runquest', 'openquest') and arg == key
                            for cmd, _, _, arg, _, _ in commands(self.rows['info'][i]['data']))
                     for i in self.quest_infos[key]):
            self.warn(node, 'Nie znaleziono startu w dialogach. Sprawdź skrypty.')
        if delivery and self.quest_infos[key] and not any(
                self.rows['info'][i]['data'].get('ConditionType') == '8' or
                any(cmd == 'succeedquest' and arg == key
                    for cmd, _, _, arg, _, _ in commands(self.rows['info'][i]['data']))
                for i in self.quest_infos[key]):
            self.warn(node, 'Brak dialogu oddania (warunek 8) lub SucceedQuest. Sprawdź sposób zakończenia.')

    def source_lock(self, dialog, item, quest):
        visited = set()
        while dialog in self.rows['info'] and dialog not in visited:
            visited.add(dialog)
            data = self.rows['info'][dialog]['data']
            if quest and data.get('Quest', '').lower() == quest and data.get('ConditionType') in ('8', '10'):
                return 'Wymaga oddania lub ukończenia tego zadania · '+data['Name']
            if data.get('CondItemContainer', '').lower() in ('', 'player', 'pc_hero'):
                amounts = parts(data.get('CondItemAmounts', ''))
                for i, obj in enumerate(parts(data.get('CondItems', ''))):
                    if obj == item and amounts[i:i+1] != ['0']:
                        return 'Gracz musi już mieć przedmiot · '+data['Name']
            if item in parts(data.get('CondWearsItem', '')):
                return 'Gracz musi już nosić przedmiot · '+data['Name']
            dialog = data.get('Parent', '').strip().lower()
        return ''

    def supply(self, item, quest=''):
        rows = []
        targets = []
        if quest:
            for name in parts(self.rows['quest'][quest]['data'].get('DestinationEntity', '')):
                for xyz, _, _ in self.locations.get(name, ()):
                    targets.append(dict(key=name, xyz=xyz))
        for xyz, file, source in self.locations.get(item, ()):
            uncertain = self.sector_layers.get(file)=='unknown'
            rows.append(dict(kind='world', name=item, xyz=xyz, file=file, source=source,
                             uncertain=uncertain))
        for xyz,file,source in self.inactive.get(item,()):
            rows.append(dict(kind='world',name=item,xyz=xyz,file=file,source=source,reason='Wyłączony sektor'))

        def holder(uid, **details):
            name, xyz, path, source, _, _ = self.inventories[uid]
            rows.append(dict(name=name, xyz=xyz, file=path, source=source,
                             uid=uid if uid in self.editable else None, **details))

        for uid, amount in self.fixed.get(item, {}).items():
            holder(uid, kind='stock', amount=amount)
        for group, amount in self.loot.get(item, {}).items():
            distribution = self.distribution[group]
            mode = 'trade' if distribution in (4, 5) else 'loot'
            if not self.holders[group]:
                rows.append(dict(name=group, kind=mode, group=group, amount=amount, distribution=distribution,
                                 reason='Brak przypisania w odczytanych ekwipunkach świata'))
            for uid, enabled in self.holders[group].items():
                reason = '' if enabled else 'Handel wyłączony' if enabled is False else 'Brak ustawienia handlu'
                holder(uid, kind=mode, group=group, distribution=distribution, amount=amount, reason=reason)
        for info, slot, cmd, arg in self.grants.get(item, ()):
            record = self.rows['info'][info]
            data = record['data']
            owner = data.get('Owner', '')
            locations = self.locations.get(owner.lower(), ())
            xyz = spawn_position(arg) if cmd == 'spawn' else locations[0][0] if len(locations) == 1 else None
            reason = self.source_lock(info, item, quest)
            if cmd == 'give' and (not arg.isdigit() or int(arg) <= 0):
                reason = 'Nieprawidłowa ilość Give'
            rows.append(dict(kind=cmd, name=item if cmd == 'spawn' else owner, xyz=xyz, info=info, slot=slot, arg=arg,
                             source=record['source'], amount=None if cmd == 'spawn' else arg, reason=reason,
                             condition=data.get('ConditionType'), quest=data.get('Quest')))
        return dict(rows=rows, targets=targets, unknown=self.unknown_stacks)

    def graph(self, kind, key):
        node = kind, key
        edges = list(dict.fromkeys(self.edges[node]))
        if kind == 'quest':
            for info in sorted(self.quest_infos[key]):
                edges.extend(self.edges['info', info])
            for obj in parts(self.rows[kind][key]['data'].get('DeliveryEntities', '')):
                for group in sorted(self.loot[obj]):
                    edges.append((('treasure', group), ('item', obj), 'możliwy łup'))
                for src in self.sources[obj]:
                    edges.append((('info', src), ('item' if obj in self.rows['item'] else 'npc', obj), 'źródło'))
        return list(dict.fromkeys(edges))
