"""Synthetic CP and Adanos save observations. No installation or writes needed."""
import base64
import json
import struct
from types import SimpleNamespace
from unittest.mock import patch
import uuid
import zlib

from app import Handler
from game_saves import classic_experience, classic_hero, classic_navigation, component_tag, observe
from inventory import new_stack


uid = uuid.UUID('11223344-5566-7788-99aa-bbccddeeff00')
identity = uid.bytes_le+bytes(4)
actor = ['world',1,'Hamlar',[],None,'npc']
scene = SimpleNamespace(objects={str(uid):actor})
network = SimpleNamespace(zones={bytes(16):[(0,1,0),(500,1,0),(500,1,500),(0,1,500)]},paths={})
studio = SimpleNamespace(catalog=SimpleNamespace(world=scene,navigation=network,alternative=False))
studio.item_guids = lambda:{'it_apple':str(uid)}
studio.audit = SimpleNamespace(column=0,quest_infos={'example':{'intro','finish','missing'}})
studio.rows = dict(quest={'example':dict(data=dict(Type='0',ExperiencePoints='200',LogTopic='Topic',
                   DestinationEntity='Hamlar',DeliveryEntities='It_Apple',DeliveryAmounts='2'))},
                   item={'it_apple':dict(name='It_Apple')},text={'info_intro':dict(data=['Hello'])},
                   info={k:dict(name=k.title()) for k in ('intro','finish','missing')})


def classic(x=100,duplicate=False,flag=1,log_version=1,nav=b''):
    names = [b'demo.lrentdat',b'gCQuestManager_PS',b'Quests',b'Name',b'Status',b'DeliveryCounter',b'Example']
    names += [b'LogText',b'FO_Hamlar',b'INFO_INTRO',b'Intro',b'FINISH',b'Type',b'ExperiencePoints',
              b'LogTopic',b'Topic',b'DestinationEntity',b'Hamlar',b'FinishedQuests',b'DeliveryEntities',
              b'It_Apple',b'DeliveryAmounts']

    def field(key,data):
        return struct.pack('<HHHI',key,0,30,len(data))+data

    def record(fields):
        body = struct.pack('<HI',30,len(fields))+b''.join(fields)
        return struct.pack('<HI',83,len(body))+body

    quest = record([field(3,b'\6\0'),field(4,struct.pack('<HI',1,2)),field(5,struct.pack('<BIi',1,1,4)),
                    field(7,struct.pack('<BIHHH',1,1,log_version,8,9)),field(12,struct.pack('<HI',1,0)),
                    field(13,struct.pack('<i',200)),field(14,struct.pack('<H',15)),field(16,struct.pack('<H',17)),
                    field(18,struct.pack('<BI',1,0)),field(19,struct.pack('<BIH',1,1,20)),
                    field(21,struct.pack('<BIi',1,1,1))])
    manager = b'\1\0\1\1\0\1\1\0\1\0\0S\0'+record([field(2,b'\1\1\0\0\0\1\0\1'+quest)])
    manager += struct.pack('<HBIHI',4,55,68,4,2)
    manager += struct.pack('<HHIB',10,2,0,flag)+struct.pack('<HHIB',11,2,0,0)+bytes(44)
    pose = struct.pack('<16f',1,0,0,0,0,1,0,0,0,0,1,0,x or 0,400,300,1)
    body = b'S\0\1'+pose if x is not None else b'S\0\0\0'
    body += nav
    obj = identity+struct.pack('<I',len(body))+body
    layer = struct.pack('<I',1+duplicate)+obj*(1+duplicate)
    at = 26+len(manager)+len(layer)
    directory = struct.pack('<BIHI',1,1,0,26+len(manager))
    strings = struct.pack('<BI',1,len(names))+b''.join(struct.pack('<H',len(n))+n for n in names)
    raw = struct.pack('<H6I',1,at+len(directory),1,75,20108,14,at)+manager+layer+directory+strings
    data = zlib.compress(raw)
    return b'GENOMFLE'+struct.pack('<II',len(raw),len(data))+data


def adanos(second,x=1,session='run1',layers='abc',dead=False):
    entry = dict(dead=dead)
    if x is not None:
        entry['feet'] = [x,2,-3]
    return json.dumps(dict(format='adanos-save',version=3,saved_at=f'2026-12-27 10:00:{second:02d}',
        playthrough=session,content=dict(world='G3_World_01',layer_hash=layers,alternative_balancing=True),
        hero=dict(origin=[0,200,600]),world=dict(npcs={identity.hex():entry}),
        dialogue=dict(quests={'EXAMPLE':dict(status=1,counters=[3])}))).encode()


def probe(*samples,npc='Hamlar',quest='Example'):
    return observe(studio,[(str(i),data) for i,data in enumerate(samples)],npc,quest)


def reject(*samples):
    try:
        probe(*samples)
    except ValueError:
        return
    raise AssertionError('Expected invalid or incompatible saves to be rejected')


def check_classic_hero():
    names = ['gCInventory_PS','gCAttribute','gCStat','ALC','STR','DEX','HP','MP','SP']
    def intern(key):
        if key not in names:
            names.append(key)
        return names.index(key)
    def component(kind,body):
        return component_tag(names,kind)+struct.pack('<HBHHI',1,0,83,83,len(body))+body
    amounts = (2,3)
    stacks = b''.join(new_stack(intern,b'\1\0\1'+identity,struct.pack('<i',n),bytes(4)) for n in amounts)
    body = struct.pack('<HIHHHI',30,1,0,0,30,0)+bytes(4)+struct.pack('<I',2)+stacks
    attrs = b''.join(struct.pack('<H',3+i%6)+component('gCAttribute',bytes(6)) for i in range(15))
    xp = b'\1\x0a'+bytes(13)+struct.pack('<i',4410)+bytes(62)+struct.pack('<I',15)+attrs
    assert classic_experience(xp,names)==4410
    assert classic_experience(xp[1:],names) is None and classic_experience(xp[:-1],names) is None
    entity = b'S\0\0\0'+component('gCInventory_PS',body)+xp
    layer = struct.pack('<I',1)+identity+struct.pack('<I',len(entity))+entity
    raw = bytes(22)+struct.pack('<I',26+len(layer))+layer
    items = {'Apple':str(uid),'Unknown':None,'Other':str(uuid.UUID(int=42))}
    result = classic_hero(raw,names,[(26,'test.lrentdat')],identity,items)
    assert result==dict(experience=4410,items={'Apple':5,'Unknown':None,'Other':0})


def check_navigation():
    from navigation import Network,guid
    key = uid.bytes_le
    def record(path,extra=b'',x=112):
        return (b'\1\0\1'+identity+b'\1\0'+bytes([bool(extra)])+extra+
                struct.pack('<3f',x,400,300)+identity+bytes([path])+b'?\0\x0e\7\0\0\0?\0\4\0\0\0\0O\0')
    zone = record(0)
    path = record(1,bytes(20))
    for bad in [path+path,path[:-1],path.replace(identity,bytes(20)),record(2),record(0,x=float('nan')),
                zone.replace(identity,bytes(20),1)]:
        assert classic_navigation(bad) is None
    npc = probe(classic(nav=zone))['observations'][0]['npc']
    assert npc['navReference']==dict(kind='zone',match='unknown',xyz=[112,400,300],id=guid(key),gapCm=12)
    network.paths[key] = ()
    missing = probe(classic(None,nav=path))['observations'][0]['npc']
    assert missing['xyz'] is None and missing['navReference']['match']=='source'
    assert 'gapCm' not in missing['navReference']
    network.paths.clear()
    studio.nav_plan = dict(native=True,links=[1])
    studio.catalog.signature = studio.signature = 'sample'
    net = Network()
    net.zones[b'z'*16] = network.zones[bytes(16)]
    net.paths[key] = ([(0,200,300),(200,300,300)],(None,None))
    net.path_radii[key] = (10,30)
    with patch('native_navigation.compile_project',return_value=({'connections':[dict(id=guid(key))]},{})), \
         patch('native_navigation.exported_network',return_value=net):
        cp = probe(classic(nav=path))
        sample = cp['observations'][0]['npc']
        assert sample['navReference']['match']=='project' and not cp['routeVerified']
        for n in (sample,probe(adanos(1))['observations'][0]['npc']):
            assert n['projectZonesXZ']==[guid(b'z'*16)]
            assert n['projectPathsXZ']==[dict(id=guid(key),link=1,axisCm=0,heightDeltaCm=150)]
        assert probe(adanos(1,3))['observations'][0]['npc']['projectPathsXZ']==[]
    studio.signature = 'stale'
    stale = probe(classic(nav=path))
    assert stale['navigationError'] and stale['observations'][0]['npc']['navReference']['match']=='unknown'
    studio.nav_plan = {}


check_navigation()
check_classic_hero()
rows = probe(classic(),classic(300),classic(None))['observations']
quest = rows[0]['quest']
assert quest['status']==2 and quest['counters']==[4]
assert quest['infoFlags']=={'intro':1,'finish':0,'missing':None}
assert quest['journal']==[dict(speaker='FO_Hamlar',textKey='INFO_INTRO',studioText='Hello')]
assert quest['differences']=={'DeliveryAmounts':'2'} and quest['definition']['DeliveryAmounts']=='1'
reject(classic(flag=2))
reject(classic(log_version=2))
assert rows[0]['npc']['xyz']==[100,400,300] and rows[0]['npc']['zonesXZ']==['0'*40]
assert rows[1]['npc']['separationM']==2 and rows[2]['npc']['xyz'] is None
assert probe(classic(),npc='',quest='Missing')['observations'][0]['quest'] is None
report = probe(adanos(3,3),adanos(1),adanos(2,None),npc=str(uid))
assert not report['routeVerified'] and not report['installationVerified'] and report['balancingMismatch']
first,missing,last = report['observations']
assert first['npc']['xyz']==[100,400,300] and first['quest']==dict(status=1,counters=[3],infoLists={})
save = json.loads(adanos(1))
save['inventory'] = [dict(item='It_Apple',amount=1),dict(item='it_apple',amount=2)]
save['dialogue']['progress'] = dict(experience=1200)
later = json.loads(adanos(2))
later['inventory'] = [dict(item='It_Apple',amount=1)]
later['dialogue']['progress'] = dict(experience=1400)
ordered = probe(json.dumps(later).encode(),json.dumps(save).encode())['observations']
assert ordered[0]['hero']==dict(experience=1200,items={'It_Apple':3})
assert ordered[1]['hero']==dict(experience=1400,items={'It_Apple':1},experienceDelta=200,itemDelta={'It_Apple':-2})
assert 'experienceDelta' not in probe(adanos(1),json.dumps(later).encode())['observations'][1]['hero']
reject(json.dumps({**save,'inventory':[dict(item='It_Apple',amount=-1)]}).encode())
line = dict(speaker='Hamlar',text='Dziękuję za jabłko!',player=False)
save['dialogue'].update(quest_logs={'EXAMPLE':[line]},given_infos=['Intro','Other'],logged_infos=[])
save['dialogue']['quests']['Wüste'] = dict(status=0,counters=[])
mixed = json.dumps(save,ensure_ascii=False).encode().replace('ü'.encode(),b'\xfc')
result = probe(mixed)['observations'][0]['quest']
assert result['journal']==[line] and result['infoLists']==dict(given_infos=['intro'],logged_infos=[])
assert probe(mixed,quest='Wüste')['observations'][0]['quest']['status']==0
save['dialogue']['quest_logs']['EXAMPLE'][0]['player'] = 'false'
reject(json.dumps(save).encode())
assert missing['npc']['xyz'] is None and 'separationM' not in last['npc']
rows = probe(adanos(1),adanos(2,dead=True),adanos(3))['observations']
assert rows[1]['npc']['dead'] and all('separationM' not in row['npc'] for row in rows)
reject(adanos(1,dead='false'))
reject(adanos(1).replace(b'"alternative_balancing": true',b'"alternative_balancing": 1'))
assert probe(adanos(1).replace(identity.hex().encode(),b'0'*40))['observations'][0]['npc']['present'] is False
reject(classic()[:-1])
reject(classic(duplicate=True))
reject(classic(float('nan')))
reject(adanos(1),classic())
reject(adanos(1),adanos(2,session='run2'))
reject(adanos(1),adanos(2,layers='def'))
reject(adanos(1,float('inf')))
reject(*(adanos(i) for i in range(13)))
request = SimpleNamespace(server=SimpleNamespace(studio=studio,revision=1),headers={'X-Revision':'1'},path='/save-check')
payload = dict(npc='Hamlar',quest='Example',files=[dict(name='sample',data=base64.b64encode(classic()).decode())])
assert Handler.action(request,payload)['observations'][0]['quest']==quest
payload['files'][0]['data'] += '!'
try:
    Handler.action(request,payload)
except ValueError:
    pass
else:
    raise AssertionError('Expected invalid base64 to be rejected')
scene.objects[str(uuid.UUID(int=2))] = actor
reject(adanos(1))
assert probe(adanos(1),npc=str(uid))['actor']['uid']==str(uid)
print('OK · CP and Adanos positions, missing data, quest state, mixed sessions, GUIDs and corrupt input')


def test_ardea():
    from game_saves import ardea_report
    header = (b'beliar-ardea-v1\tclassic\t1.75.20108.14\tG3S_HamlarApple\n'
              b'frame\tms\tstatus\txp\tapples\tdialog\tchoices\tstart_flags\tfinish_flags\n')
    rows = [b'1\t0\t0\t500\t0\t2\t2\t3\t1\n',b'2\t100\t0\t500\t0\t2\t0\t5\t1\n',
            b'3\t200\t1\t500\t0\t2\t2\t9\t1\n',b'4\t300\t1\t500\t1\t0\t0\t9\t1\n',
            b'5\t400\t1\t500\t1\t2\t2\t9\t3\n',b'6\t500\t1\t500\t1\t2\t0\t9\t5\n',
            b'7\t600\t2\t600\t0\t2\t0\t9\t9\n',b'8\t700\t2\t600\t0\t0\t0\t9\t9\n',
            b'9\t800\t2\t600\t0\t2\t2\t9\t9\n']
    raw = header+b''.join(rows)
    report = ardea_report(raw)
    request.path = '/ardea-trace'
    assert Handler.action(request,dict(data=base64.b64encode(raw).decode()))==report
    assert [s['status'] for s in report['states']]==[0,1,2]
    assert report['loaded'] and not report['installationVerified']
    assert report['events']==dict(startListed=0,startCurrent=100,menuWithoutApple=200,finishListed=400,
                                  finishCurrent=500,laterMenu=800)
    d = report['delivery']
    assert d['valid'] and d['current'] and d['given'] and d['xp']==100 and d['apples']==-1
    active = raw.replace(rows[5],b'6\t500\t1\t600\t1\t2\t1\t9\t7\n')
    assert ardea_report(active)['delivery']['xp']==100
    assert 'repeat' not in report
    again = raw.replace(rows[-1],b'9\t800\t2\t600\t1\t2\t2\t9\t9\n')
    closed = again+b'10\t900\t2\t600\t1\t0\t0\t9\t9\n'
    repeat = ardea_report(closed)['repeat']
    assert repeat['valid'] and repeat['xp']==repeat['apples']==0 and not repeat['current']
    assert 'repeat' not in ardea_report(again)
    repeat = ardea_report(again+b'10\t900\t2\t700\t0\t0\t0\t9\t9\n')['repeat']
    assert repeat['xp']==100 and repeat['apples']==-1
    assert not ardea_report(again+b'11\t1000\t2\t700\t0\t0\t0\t9\t9\n')['repeat']['valid']
    gap = ardea_report(raw.replace(rows[5],b''))
    assert gap['gaps']==1 and not gap['delivery']['valid'] and gap['delivery']['xp'] is None
    assert 'delivery' not in ardea_report(header+b''.join(rows[:7]))
    assert 'delivery' not in ardea_report(raw.replace(rows[5],b'6\t500\t1\t500\t1\t0\t0\t9\t1\n'))
    assert ardea_report(raw.replace(rows[6],b'7\t600\t2\t600\t0\t0\t0\t9\t9\n'))['delivery']['toMs']==600
    other = ardea_report(raw.replace(b'\t2\t2\t9\t1\n',b'\t1\t2\t9\t1\n'))
    assert 'menuWithoutApple' not in other['events']
    bad = ardea_report(raw.replace(rows[2],rows[2][:-2]+b'3\n').replace(rows[-1],rows[-1][:-2]+b'11\n'))
    assert bad['events']['listedWithoutApple']==200 and bad['events']['listedAgain']==800
    assert not ardea_report(header+b'1\t0\t-1\t500\t-1\t0\t0\t0\t0\n')['loaded']
    for data in (header,raw[:-1],raw.replace(b'1.75',b'1.74'),raw+rows[0],
                 raw.replace(rows[0],rows[0][:-2]+b'2\n'),raw.replace(b'6\t500\t',b'6\t401\t')):
        try:
            ardea_report(data)
        except ValueError:
            continue
        raise AssertionError('Malformed CP recording accepted')


test_ardea()
print('OK · Ardea control, dialogue samples, counters, gaps, ambiguous intervals and invalid input')
