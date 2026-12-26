"""Replay a quest from initial facts without executing game scripts or writing saves."""
from collections import Counter
import re

from analysis_g3 import commands, parts
from formats import LANGS, check


def amounts(text):
    result = Counter()
    for entry in parts(text):
        key, sep, n = entry.partition('=')
        check(key and (not sep or re.fullmatch(r'\d{1,9}', n)), f'Zła ilość • {entry}')
        result[key.strip()] += int(n) if sep else 1
    return result


def pairs(data, names, values, default):
    required = parts(data.get(names, ''))
    counts = parts(data.get(values, ''))
    for i, key in enumerate(required):
        number = counts[i] if i < len(counts) else default
        yield key, int(number) if number.isdigit() else -1


def number(v):
    try:
        return int(v or 0)
    except ValueError:
        return 0


def simulate(studio, key, initial, steps):
    rows = studio.rows
    quest = rows['quest'][key]['data']
    infos = rows['info']
    lang = 2*LANGS.index(studio.meta['language'])
    state = {k: 'done' for k in parts(initial.get('finished', ''))}
    state[key] = initial.get('status', 'open')
    inventory = amounts(initial.get('items', ''))
    kills = amounts(initial.get('kills', ''))
    events = set(parts(initial.get('events', '')))
    skills = set(parts(initial.get('skills', '')))
    reputation = amounts(initial.get('reputation', ''))
    history, used, warnings = [], set(), set()
    xp = 0
    check(len(steps) <= 150, 'Osiągnięto limit 150 kroków.')
    ids = set(studio.audit.quest_infos.get(key, ()))
    for _ in range(10):
        parents = {infos[k]['data'].get('Parent', '').lower() for k in ids}
        related = {i for i, r in infos.items() if r['data'].get('Parent', '').lower() in ids}
        added = ((parents | related) & infos.keys())-ids
        if not added:
            break
        ids.update(added)
    objective = list(pairs(quest, 'DeliveryEntities', 'DeliveryAmounts', '1'))
    typ = quest.get('Type')

    def check_counts(have, targets, allow_zero=False):
        for obj, count in targets:
            if count < 0 or (not allow_zero and count == 0):
                yield f'Nieprawidłowa ilość • {obj}'
            elif count == 0 and have[obj]:
                yield f'Wymagany brak • {obj}'
            elif have[obj] < count:
                yield f'{obj} • jest {have[obj]}, potrzeba {count}'

    def blockers(data):
        q = data.get('Quest', '').lower()
        cond = data.get('ConditionType', '3')
        parent = data.get('Parent', '').lower()
        if parent and parent not in used:
            yield 'Wymagana rozmowa '+parent
        for flag in set(parts(data.get('CondPlayerKnows', '')))-events:
            yield 'Brak zdarzenia '+flag
        for flag in set(parts(data.get('CondPlayerKnowsNot', ''))) & events:
            yield 'Wykluczające zdarzenie '+flag
        for skill in set(parts(data.get('CondHasSkill', '')))-skills:
            yield 'Brak umiejętności '+skill
        if data.get('CondItemContainer', '').lower() in ('', 'pc_hero', 'player'):
            yield from check_counts(inventory, pairs(data, 'CondItems', 'CondItemAmounts', '1'), True)
        elif data.get('CondItems'):
            warnings.add('Zawartość obcych pojemników wymaga sprawdzenia w grze.')
        cost = number(data.get('GoldCost'))
        if cost > inventory['it_gold']:
            yield f'Koszt • {cost} złota'
        if q:
            status = state.get(q, 'open')
            required = {'6': 'open', '7': 'running', '8': 'running', '10': 'done'}.get(cond)
            if required and status != required:
                yield {'open': 'Zadanie już rozpoczęte', 'running': 'Zadanie musi być w toku',
                       'done': 'Najpierw ukończ zadanie'}[required]+' • '+q
            if q == key and cond == '6':
                for prev in parts(quest.get('FinishedQuests', '')):
                    if state.get(prev) != 'done':
                        yield 'Nieukończone zadanie '+prev
            if q == key and cond == '8':
                if typ in ('0', '11'):
                    yield from check_counts(inventory, objective)
                    if not objective:
                        yield 'Brak celu dostawy'
                elif typ == '2':
                    yield from check_counts(kills, objective)
                else:
                    warnings.add('Osiągnięcie celu tego typu potwierdź w silniku gry.')
        if cond not in ('3', '6', '7', '8', '10'):
            warnings.add('Niesymulowany warunek silnika • '+cond)
        handled = {'ConditionType','CondPlayerKnows','CondPlayerKnowsNot','CondHasSkill',
                   'CondItems','CondItemAmounts','CondItemContainer'}
        for name, value in data.items():
            if name.startswith('Cond') and value and name not in handled:
                warnings.add(f'Warunek do sprawdzenia w grze • {name}')

    def options():
        choices = {}
        for i in ids:
            row = infos[i]
            data = row['data']
            reasons = list(blockers(data))
            if i in used and data.get('Permanent') != 'true':
                reasons.append('Rozmowa już wykorzystana')
            choices[i] = dict(id=i, name=row['name'], owner=data.get('Owner'), condition=data.get('ConditionType'),
                              blocked=reasons, sort=number(data.get('SortID')))
        return choices

    def finish(q):
        nonlocal xp
        if state.get(q) == 'done':
            return
        state[q] = 'done'
        target = rows['quest'].get(q, {}).get('data', {})
        xp += number(target.get('ExperiencePoints'))
        for field in ('PoliticalSuccess', 'EnclaveSuccess'):
            who = target.get(field, '').lower()
            if who and who != '0':
                reputation[who] += number(target.get(field+'Amount'))

    for i in steps:
        choices = options()
        check(i in choices, 'Rozmowa nie należy do tej gałęzi.')
        check(not choices[i]['blocked'], ' · '.join(choices[i]['blocked']))
        info = infos[i]['data']
        used.add(i)
        q = info.get('Quest', '').lower()
        cond = info.get('ConditionType')
        inventory['it_gold'] -= number(info.get('GoldCost'))
        if cond == '6' and q:
            state[q] = 'running'
        log = []
        for cmd, source, dest, arg, amount, text in commands(info):
            n = number(amount)
            if text:
                entry = rows['text'].get(text)
                log.append((source or info.get('Owner',''))+' • '+((entry['data'][lang] if entry else '') or '['+text+']'))
            if cmd == 'setgameevent':
                events.add(arg)
            elif cmd == 'cleargameevent':
                events.discard(arg)
            elif cmd in ('runquest','openquest'):
                state[arg] = 'running' if cmd == 'runquest' else 'open'
            elif cmd == 'succeedquest':
                finish(arg)
            elif cmd in ('closequest','failquest'):
                state[arg] = 'closed'
            elif cmd == 'givexp':
                xp += number(arg)
            elif cmd in ('give', 'erase','create'):
                if source in ('player','pc_hero') and cmd != 'create':
                    check(inventory[arg] >= n, f'Za mało {arg} do wykonania {cmd}.')
                    inventory[arg] -= n
                if dest in ('player','pc_hero') or (cmd == 'create' and source in ('player','pc_hero')):
                    inventory[arg] += n
            elif cmd in ('modreputenc','modreputpol'):
                reputation[dest or arg] += n
            elif cmd not in ('say','description','saysvm','end','showpicture','showsubtitle','addquestlog',''):
                warnings.add('Polecenie do sprawdzenia w grze • '+cmd)
            if cmd == 'end':
                break
        if cond == '8' and q:
            if q == key and typ in ('0','11'):
                for obj, n in objective:
                    check(inventory[obj] >= n, f'Po wykonaniu skryptu brakuje {obj}.')
                    inventory[obj] -= n
            finish(q)
        history.append(dict(name=infos[i]['name'], log=log, status=state[key], xp=xp))
    choices = sorted(options().values(), key=lambda c: (bool(c['blocked']), c['sort'], c['id']))
    return dict(status=state[key], choices=choices, items=dict(inventory), xp=xp, events=sorted(events),
                reputation=dict(reputation), history=history, warnings=sorted(warnings))
