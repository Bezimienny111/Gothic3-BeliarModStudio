"""Run with python -B test_studio.py. Write one local test package only with --fixture."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import json

from app import Handler, load_studio
from analysis_g3 import cycles
from catalog import Catalog
from formats import Template, archive, pack, table, unpack
from studio import Studio, initial

assert list(cycles({'a': ['b'], 'b': ['a']}))
assert not list(cycles({'a': ['b'], 'b': []}))
files = {'root/test.txt': b'test', 'more/in/a.ini': b'abc', 'b.info': b''}
raw = pack(files)
assert {entry[0]: unpack(raw, entry) for entry in archive(raw)} == files
server = SimpleNamespace(studio=None, loading='Start', failure='')
request = SimpleNamespace(server=server, path='/state')
assert Handler.action(request, {}) == {'loading':'Start'}
with patch('app.Studio', side_effect=OSError('Brak folderu Data')):
    try:
        load_studio(server)
    except OSError:
        assert server.failure == 'Start · Brak folderu Data'
    else:
        raise AssertionError('Błąd odczytu musi zatrzymać inicjalizację.')
stages = []
studio = Studio(selected=['P_ThiefQuests'], progress=stages.append)
assert any('Projects_compiled.pak' in stage for stage in stages)
assert any(stage.startswith('Indeksowanie') for stage in stages)
assert stages[-1] == 'Sprawdzanie powiązań i zadań'
assert studio.catalog.locations['hamlar']
assert studio.rows['quest']['bakareshchest']['mod'] == 'P_ThiefQuests'
for kind, seed, name, changes in [('npc', 'hamlar', 'G3S_Kowal', {'Level': 22, 'Voice': 'Hum_Fat_Weak'}),
                                   ('item', 'it_apple', 'It_G3S_Fruit', {'GoldValue': 123, 'MissionItem': True,
                                                                       'Texture': 'IT_G3S_Fruit.tga'})]:
    t = Template(studio.catalog.templates[kind, seed])
    assert t.edit({}) == t.data
    studio.change(kind, name, changes, base=seed, create=True)
    try:
        studio.change(kind, seed.upper(), {}, base=seed, create=True)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate')
quest = initial('quest', 'G3S_Test')
quest.update(DestinationEntity='G3S_Kowal', DeliveryEntities='It_G3S_Fruit')
studio.change('quest', 'G3S_Test', quest, create=True)
info = initial('info', 'G3S_Intro')
info.update(Owner='Hamlar', Quest='G3S_Test', ConditionType='6', InfoScript_Commands='Spawn;Give',
            InfoScript_IDs1='G3S_Kowal;It_G3S_Fruit', InfoScript_IDs2='wposg=89100/5155/-10641;1',
            InfoScript_Entities1=';npc', InfoScript_Entities2=';player', InfoScript_Texts=';')
studio.change('info', 'G3S_Intro', info, create=True)
finish = initial('info', 'G3S_End')
finish.update(Owner='G3S_Kowal', Quest='G3S_Test', ConditionType='8', InfoScript_Commands='End')
studio.change('info', 'G3S_End', finish, create=True)
fields = ['']*20
fields[14] = 'Próba kowala'
studio.change('text', 'QUEST_G3S_Test', fields, create=True)
studio.refresh()
assert not [i for i in studio.audit.issues if i[2] == 'g3s_test']
studio.change('quest', 'G3S_Test', dict(quest, DeliveryAmounts='3'))
studio.refresh()
assert any('1 z 3' in msg for _, _, key, msg in studio.audit.issues if key == 'g3s_test')
holder = studio.catalog.scene.by_name['hamlar'][0]
fruit = studio.item_guids()['it_g3s_fruit']
studio.instance_change(holder, dict(stacks=[dict(guid=fruit, amount=1, quality=0)]))
studio.refresh()
assert any('2 z 3' in msg for _, _, key, msg in studio.audit.issues if key == 'g3s_test')
studio.instance_change(holder, None)
studio.refresh()
assert any(b == ('quest', 'g3s_test') for a, b, label in studio.audit.graph('quest', 'g3s_test'))
broken = dict(quest, DeliveryEntities='It_Missing', FinishedQuests='G3S_Test', LogTopic='QUEST_Missing')
studio.change('quest', 'G3S_Test', broken)
studio.refresh()
assert len([i for i in studio.audit.issues if i[2] == 'g3s_test']) >= 3
studio.change('quest', 'G3S_Test', quest)
studio.refresh()
output = studio.package()
assert any('G3S_End' in e[0] for e in archive(output['Infos.m0x']))
assert list(table(output['stringtable.ini'])) == [('QUEST_G3S_Test', fields)]
assert json.loads(output['mod.json'])['dependencies'] == ['CNQThiefQuests']
data = output['Templates.m0x']
for e in archive(data):
    if e[0].endswith('.tple'):
        t = Template(unpack(data, e))
        if t.kind == 'npc':
            assert t.name == t.entity == 'G3S_Kowal' and t.properties()['Level'][0] == 22
        else:
            assert t.name == t.entity == 'It_G3S_Fruit' and t.properties()['GoldValue'][0] == 123
            assert t.properties()['Texture'][0] == 'IT_G3S_Fruit.tga'
if '--fixture' in sys.argv:
    folder = Path(__file__).parent/'Test'/'Mods'/'ZZ_G3S_MojaPrzygoda'
    if not folder.exists():
        game = studio.catalog.game
        studio.catalog.game = folder.parents[1]
        folder.parent.mkdir(parents=True, exist_ok=True)
        (folder.parents[1]/'Data').mkdir(exist_ok=True)
        studio.export()
        studio.catalog.game = game
    c = Catalog(folder.parents[1], [folder.name])
    assert c.rows['quest']['g3s_test']['data'] == quest
    assert c.rows['info']['g3s_intro']['data']['InfoScript_Commands'] == 'Spawn;Give'
    assert c.rows['text']['quest_g3s_test']['data'] == fields
    assert 'g3s_kowal' in c.rows['npc'] and 'it_g3s_fruit' in c.rows['item']
demo = studio.opened('Przyklad_Ardea')
assert len(demo.changes) == 8
assert not [i for i in demo.audit.issues if tuple(i[1:3]) in demo.changes]
assert 'Infos.m0x' in demo.package()
print('OK • G3V0 / TPLE / Infos / Quests / Strings / walidacja / graf / manifest / projekt')
