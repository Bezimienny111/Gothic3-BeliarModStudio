"""Integration with this installation. All edits and export checks stay in memory."""
from copy import deepcopy
import json

from catalog import entities
from formats import Template, archive, genome, unpack, u32
from native import Scene, template_nav
from inventory import stack_rows
from conflicts import compare_file, compare_text
from simulation import simulate
from studio import HOME, Studio

s = Studio()
scene = s.catalog.scene
settings = s.settings('npc', 'hamlar')
npc = settings['actors'][0]
uid = npc['id']
rt = deepcopy(npc['fields']['routines'])
rt['rows'].append(['StudioTest', *rt['rows'][0][1:]])
rt['active'] = 'StudioTest'
town = s.settings('enclave', 'ardea')['actors'][0]
s.instance_change(town['id'], dict(PoliticalAlignment=3, PlayerFame=15))
s.instance_change(uid, dict(routines=rt, TradeEnabled=True, TreasureSet1='TS_Test', PoliticalAlignment=3))
apple = dict(guid=s.item_guids()['it_apple'], amount=3, quality=0)
s.instance_change(uid, dict(stacks=[apple]))
chest = next(i for i, (path, _, name, *_) in scene.actors.items()
             if 'Chest' in name and i in scene.inventories and not scene.inventories[i][-1])
s.instance_change(chest, dict(stacks=[apple]))
s.change('npc', 'Hamlar', {'Routine': rt['active']}, extra=dict(routines=rt))
output = s.package()
a = output['Templates.m0x']
t = Template(unpack(a, archive(a)[0]))
assert template_nav(t)[3] == rt and u32(t.data, t.start) == t.end-t.start-4
a = output['Projects_compiled.m0x']
n = Scene()
for entry in archive(a):
    r = unpack(a, entry)
    end, names, _ = genome(r)
    n.index(entry[0], 'test', r, names, entities(r, end, names))
for i in (chest, uid):
    assert n.read(i)['fields']['stacks'] == [dict(apple, index=0)]
assert n.read(uid)['fields']['routines'] == rt and n.read(uid)['fields']['TradeEnabled']
assert n.read(uid)['fields']['TreasureSet1'] == 'TS_Test'
assert n.read(town['id'])['fields']['PlayerFame'] == 15
assert n.read(town['id'])['fields']['PoliticalAlignment'] == n.read(uid)['fields']['PoliticalAlignment'] == 3
assert all(scene.read(i)['fields'] == n.read(i)['fields'] for i in n.actors if i not in (uid, town['id'], chest))
s.refresh()
fixed = [r for r in s.audit.supply('it_apple')['rows'] if r['kind'] == 'stock']
assert {chest, uid} <= {r['uid'] for r in fixed if r['amount'] == 3}
s.instance_change(uid, dict(stacks=s.stock(uid)['fields']['stacks']))
assert 'stacks' not in s.instances[uid] and s.instances[uid]['TradeEnabled']
print('OK • stosy NPC i skrzyni w eksporcie oraz cofnięcie samego ekwipunku', flush=True)
print('OK • rutyny NPC', len(n.actors), flush=True)
s.instances.clear()
s.changes.clear()
base = 'ts_trader_mid_general'
stock = s.detail('treasure', base)
stacks = stock['stacks']
stacks[0]['amount'] = 7
stacks.append(dict(guid=stock['items']['it_apple'], amount=3, quality=0))
s.change('treasure', 'TS_Test', dict(MaxTransferStacks=100), base, True, extra=dict(stacks=stacks))
data = s.package()['Templates.m0x']
t = Template(unpack(data, next(e for e in archive(data) if e[0].endswith('.tple'))))
assert t.name == 'TS_Test' and t.properties()['MaxTransferStacks'][0] == 100
assert stack_rows(t) == [dict(row, index=i) for i, row in enumerate(stacks)]
assert u32(t.data, t.start) == t.end-t.start-4
print('OK • handel i enklawy', flush=True)
s.change('npc', 'Hamlar', dict(TreasureSet1='TS_Test'))
s.refresh()
links = s.audit.graph('treasure', 'ts_test')
assert any(('npc', 'hamlar') == a for a, b, label in links)
assert any(('item', 'it_apple') == b for a, b, label in links)
def trade_offer():
    return [r for r in s.audit.supply('it_apple')['rows'] if r.get('group') == 'ts_test']

assert len(trade_offer()) == 1 and not trade_offer()[0].get('xyz')
s.instance_change(uid, dict(TreasureSet3='TS_Test', TradeEnabled=False))
s.refresh()
assert trade_offer()[0]['reason'] == 'Handel wyłączony' and 'ts_test' not in s.audit.available_sets
s.instance_change(uid, dict(TradeEnabled=True))
s.refresh()
assert not trade_offer()[0]['reason'] and 'ts_test' in s.audit.available_sets
s.instances.clear()
delta = compare_file('test.tple', s.catalog.templates['treasure',base], t.data, 'A', 'B', True)
assert ['MaxTransferStacks', stock['data']['MaxTransferStacks'], 100] in delta['changes']
diff = compare_text('INFO', dict(source='A', mod='a', data=['']*20), ['']*14+['Nowy']+['']*5, 'B')
assert diff['changes'] == [['Polish', '', 'Nowy']]
tree = s.branch('bpankratz31000')
assert tree['root'] == 'bpankratz31079' and 'bpankratz31000' in tree['nodes'][tree['root']]['children']
parent = tree['nodes'][tree['root']]['data']
s.change('info', parent['Name'], dict(parent, Parent='BPANKRATZ31000'))
s.refresh()
assert s.branch('bpankratz31000')['issue'] == 'Pętla rodziców'
print('OK • konflikty, powiązania łupów i drzewo rozmowy', flush=True)
s.changes.clear()
for edit in json.loads((HOME/'Projekty/Przyklad_Ardea.json').read_text('utf8'))['edits']:
    s.change(**edit)
s.refresh()
q = 'g3s_hamlarapple'
steps = [q+'_start', q+'_finish']
result = simulate(s, q, {}, steps[:1])
assert result['status'] == 'running' and all(c['blocked'] for c in result['choices'])
result = simulate(s, q, {'items': 'It_Apple=1'}, steps)
assert result['status'] == 'done' and result['xp'] == 100 and not result['items']['it_apple']
print('OK • symulacja z blokadą i sukcesem', flush=True)
assert s.audit.source_lock(steps[1], 'it_apple', q)
assert not s.audit.source_lock(steps[0], 'it_apple', q)
assert s.audit.supply('it_bread', 'abe_bringbread')['targets'][0]['key'] == 'abe'
