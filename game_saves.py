"""Read selected NPC and quest observations from save files, without loading a game."""
from collections import Counter
from typing import NamedTuple
from datetime import datetime
import json
import math
import re
import struct
import subprocess
import uuid
import zlib

from formats import LANGS, check, u32
from inventory import parse_stacks, rows_from_stacks
from native import properties
from navigation import contains, guid
from simulation import pairs

MAX_FILE = 32*1024**2
INFO_LOADED, INFO_LISTED, INFO_CURRENT, INFO_GIVEN = 1, 2, 4, 8


class ArdeaSample(NamedTuple):
    frame: int
    ms: int
    status: int
    xp: int
    apples: int
    dialog: int
    choices: int
    start: int
    finish: int


def ardea_samples(data):
    check(len(data)<=1024**2 and data.endswith(b'\n'),'Niepełny plik TSV z Ardei lub przekroczony limit 1 MiB.')
    rows = data.splitlines()
    check(rows[:2]==[b'beliar-ardea-v1\tclassic\t1.75.20108.14\tG3S_HamlarApple',
                     b'frame\tms\tstatus\txp\tapples\tdialog\tchoices\tstart_flags\tfinish_flags'],
          'Wybierz nagranie zadania w Ardei z BELIAR_ARDEA_TRACE.')
    check(len(rows)>2,'Brak pomiarów bohatera. Sprawdź, czy wczytano świat gry.')
    frame,ms = 0,-100
    for row in rows[2:]:
        fields = row.split(b'\t')
        check(len(fields)==9 and all(re.fullmatch(rb'-?[0-9]{1,10}',v) for v in fields),'Uszkodzony wiersz nagrania z Ardei.')
        s = ArdeaSample(*map(int,fields))
        check(frame<s.frame<=6001 and ms+(s.frame-frame)*100<=s.ms<=600000,
              'Niespójna numeracja lub czas próbek z Ardei.')
        check(-1<=s.status<=7 and 0<=s.xp<=2147483647 and -1<=s.apples<=2147483647
              and 0<=s.dialog<=2 and 0<=s.choices<=65535 and (s.dialog or not s.choices),
              'Nieprawidłowy stan zadania lub bohatera w nagraniu.')
        for flags in (s.start,s.finish):
            check(0<=flags<=15 and (not flags or flags&INFO_LOADED) and (not flags&INFO_LISTED or s.choices)
                  and (not flags&INFO_CURRENT or s.dialog),'Niespójne flagi dialogu w nagraniu.')
        check(not (s.start&s.finish&INFO_CURRENT),'Dwie aktywne kwestie w jednej próbce.')
        frame,ms = s.frame,s.ms
        yield s


def dialogue_deltas(rows,first,end):
    a,b = rows[first],rows[end]
    interval = rows[first:end+1]
    continuous = all(y.frame==x.frame+1 and y.ms-x.ms<=350 for x,y in zip(interval,interval[1:]))
    valid = continuous and all(x.apples>=0 and x.finish&INFO_LOADED for x in interval)
    return dict(fromMs=a.ms,toMs=b.ms,continuous=continuous,valid=valid,
                applesBefore=a.apples,applesAfter=b.apples if b.apples>=0 else None,
                xpBefore=a.xp,xpAfter=b.xp,
                apples=b.apples-a.apples if valid else None,xp=b.xp-a.xp if valid else None,
                current=any(x.finish&INFO_CURRENT for x in interval),given=bool(b.finish&INFO_GIVEN))


def dialogue_report(data,project,language=None):
    """Match Adanos menu entries and spoken text independently of subsequent script commands."""
    check(len(data)<=4*1024**2,'Dialogue trace exceeds 4 MiB.')
    rows = data.decode('utf-8-sig').splitlines()
    check(rows and rows[0]=='frame\tphase\tspeaker\ttext_id\tvoice\ttext','Expected Adanos dialogue-frames.tsv.')
    language = language or project['meta']['language']
    column = 2*LANGS.index(language)
    options,texts = {},{}
    for edit in project['edits']:
        key = edit['name'].casefold()
        if edit['kind']=='info':
            options[key] = edit['data'].get('Owner','').casefold()
        elif edit['kind']=='text':
            texts[key] = edit['data'][column]
    choices,lines = [],[]
    previous = -1
    for number,row in enumerate(rows[1:],2):
        fields = row.split('\t',5)
        check(len(fields)==6 and fields[0].isascii() and fields[0].isdigit()
              and int(fields[0])>=previous,f'Invalid dialogue trace row {number}.')
        frame,phase,speaker,ids,voice,text = fields
        previous = int(frame)
        if phase=='choices':
            for name in ids.split(';'):
                if name and options.get(name.casefold())==speaker.casefold():
                    choices.append(dict(frame=previous,speaker=speaker,info=name))
        elif phase=='line' and ids.casefold() in texts:
            expected = texts[ids.casefold()]
            lines.append(dict(frame=previous,speaker=speaker,textId=ids,text=text,
                              matchesTranslation=bool(expected) and text==expected))
    return dict(language=language,choices=choices,lines=lines)


def ardea_report(data):
    """Keep menu observations, quest transitions and player deltas separate."""
    rows = list(ardea_samples(data))
    states = []
    events = {}
    gaps = 0
    for i,s in enumerate(rows):
        if i and (s.frame!=rows[i-1].frame+1 or s.ms-rows[i-1].ms>350):
            gaps += 1
        if not states or states[-1]['status']!=s.status:
            states.append(dict(ms=s.ms,status=s.status))
        if s.dialog!=2:
            continue
        for key,bits in [('start',s.start),('finish',s.finish)]:
            if bits&INFO_LISTED:
                events.setdefault(key+'Listed',s.ms)
            if bits&INFO_CURRENT:
                events.setdefault(key+'Current',s.ms)
        if s.status==1 and s.apples==0 and s.choices and s.finish&INFO_LOADED:
            events.setdefault('listedWithoutApple' if s.finish&INFO_LISTED else 'menuWithoutApple',s.ms)
    result = dict(quest='G3S_HamlarApple',engine='classic',samples=len(rows),gaps=gaps,
                  states=states,events=events,installationVerified=False,
                  loaded=any(s.status>=0 and s.start&s.finish&INFO_LOADED for s in rows))
    # Compare from the last offer with an apple to the first exit after success.
    # Do not bridge distinct conversations. Other game events may affect both counters.
    offer = None
    for i,s in enumerate(rows):
        if s.status not in (1,2) or (s.dialog!=2 and s.status!=2):
            offer = None
        elif s.status==1 and s.apples>0 and s.finish&INFO_LISTED and not s.finish&(INFO_CURRENT|INFO_GIVEN):
            offer = i
        if offer is None or s.status!=2:
            continue
        end = next((j for j in range(i,len(rows)) if rows[j].dialog!=2),None)
        if end is None:
            break
        if any(x.status!=2 for x in rows[i:end+1]):
            break
        result['delivery'] = dialogue_deltas(rows,offer,end)
        # A second apple distinguishes a missing delivery condition from a completed quest.
        again = None
        for j in range(end+1,len(rows)):
            later = rows[j]
            if later.status!=2:
                break
            if later.dialog==2 and later.choices and later.finish&INFO_LOADED:
                events.setdefault('listedAgain' if later.finish&INFO_LISTED else 'laterMenu',later.ms)
                if later.apples>0 and again is None:
                    again = j
            if later.dialog!=2 and again is not None:
                result['repeat'] = dialogue_deltas(rows,again,j)
                break
        break
    return result


def classic_data(data):
    check(len(data)>=16 and data[:8]==b'GENOMFLE','Expected a CP save data file (.g3savcpxdat).')
    size,packed = struct.unpack_from('<II',data,8)
    check(26<=size<=128*1024**2 and packed==len(data)-16,'Invalid CP save size.')
    stream = zlib.decompressobj()
    raw = stream.decompress(data[16:],size+1)
    check(len(raw)==size and stream.eof and not stream.unused_data,'Incomplete CP save data.')
    check(raw[:2]==b'\1\0' and struct.unpack_from('<4I',raw,6)==(1,75,20108,14),
          'Supported classic save version: CP 1.75.20108.14.')
    table,at = u32(raw,2),u32(raw,22)
    check(26<=at<table<len(raw)-4 and raw[at]==raw[table]==1,'Invalid CP tables.')
    count = u32(raw,at+1)
    check(0<count<=65536 and at+5+6*count==table,'Invalid layer index.')
    names = []
    pos = table+5
    check(u32(raw,table+1)<=65536,'Invalid CP string count.')
    for _ in range(u32(raw,table+1)):
        length, = struct.unpack_from('<H',raw,pos)
        pos += 2
        check(pos+length<=len(raw),'Truncated CP string.')
        names.append(raw[pos:pos+length].decode('latin1'))
        pos += length
    check(pos==len(raw),'Unexpected CP string data.')
    layers = sorted((offset,names[key]) for key,offset in struct.iter_unpack('<HI',raw[at+5:table]))
    check(all(26<=o<at and name.lower().endswith('.lrentdat') for o,name in layers),
          'Invalid CP layer reference.')
    return raw,names,layers


def classic_entity(raw,layers,identifier):
    found = None
    for i,(start,name) in enumerate(layers):
        limit = layers[i+1][0] if i+1<len(layers) else u32(raw,22)
        pos = start+4
        check(pos<=limit and u32(raw,start)<=(limit-pos)//28,'Invalid CP entity count.')
        for _ in range(u32(raw,start)):
            check(pos+28<=limit,'Truncated CP entity.')
            end = pos+24+u32(raw,pos+20)
            check(pos+28<=end<=limit and raw[pos+24:pos+27] in (b'S\0\0',b'S\0\1'),
                  'Unsupported CP entity.')
            if raw[pos:pos+20]==identifier:
                check(found is None,'Ambiguous NPC identifier in CP save.')
                found = name,raw[pos+24:end]
            pos = end
    return found


# Observed CP 1.75.20108.14 layout. Require the same nonzero ID on both
# sides of the optional second reference and the navigation coordinates.
NAV_REFERENCE = re.compile(
    rb'\x01\0\x01(?P<key>.{16})\0{4}\x01\0(?:\0|\x01.{16}\0{4})'
    rb'(?P<position>.{12})(?P=key)\0{4}(?P<path>[\0\x01])'
    rb'\x3f\0\x0e\x07\0{3}\x3f\0.\0{4}\x4f\0',re.S)


def classic_navigation(entity):
    rows = NAV_REFERENCE.finditer(entity)
    row = next(rows,None)
    if row is None or next(rows,None) is not None or not any(row['key']):
        return None
    xyz = struct.unpack('<3f',row['position'])
    if not all(abs(v)<1000000 for v in xyz):
        return None
    return dict(id=guid(row['key']),kind='path' if row['path']==b'\1' else 'zone',xyz=xyz)


def classic_position(raw,layers,identifier):
    found = classic_entity(raw,layers,identifier)
    if not found:
        return dict(present=False,xyz=None)
    layer,entity = found
    xyz = None
    if entity[2]:
        check(len(entity)>=67,'Truncated CP transform.')
        matrix = struct.unpack_from('<16f',entity,3)
        check(all(math.isfinite(x) for x in matrix) and
              all(abs(matrix[j])<.001 for j in (3,7,11)) and abs(matrix[15]-1)<.001,
              'Invalid CP transform.')
        xyz = matrix[12:15]
    result = dict(present=True,xyz=xyz,layer=layer)
    ref = classic_navigation(entity)
    if ref:
        result['navReference'] = ref
        if xyz:
            ref['gapCm'] = round(math.dist(xyz,ref['xyz']),2)
        ref['xyz'] = [round(v,2) for v in ref['xyz']]
    return result


def component_tag(names,kind):
    return b'\1\0\1\1\0\1'+struct.pack('<H',names.index(kind))


def classic_experience(entity,names):
    # CP 1.75 has no field label here. Only report an estimate on the observed hero layout.
    if 'gCAttribute' not in names or 'gCStat' not in names:
        return None
    tags = tuple(component_tag(names,k) for k in ('gCAttribute','gCStat'))
    first = min((i for tag in tags if (i:=entity.find(tag))>=0),default=-1)
    if first<87 or entity[first-87:first-72]!=b'\1\x0a'+bytes(13):
        return None
    count = u32(entity,first-6)
    if not 15<=count<=128:
        return None
    pos = first
    keys = set()
    for _ in range(count):
        if pos+19>len(entity) or not entity.startswith(tags,pos):
            return None
        key, = struct.unpack_from('<H',entity,pos-2)
        if key>=len(names):
            return None
        keys.add(names[key])
        pos += 21+u32(entity,pos+15)
    if pos-2>len(entity) or not {'ALC','STR','DEX','HP','MP','SP'}.issubset(keys):
        return None
    xp, = struct.unpack_from('<i',entity,first-72)
    return xp if xp>=0 else None


def classic_hero(raw,names,layers,hero_id,items):
    found = classic_entity(raw,layers,hero_id) if hero_id else None
    if not found:
        return None
    _,entity = found
    hero = dict(experience=classic_experience(entity,names),items=None)
    if not items or 'gCInventory_PS' not in names:
        return hero
    tag = component_tag(names,'gCInventory_PS')+b'\1\0\0S\0S\0'
    if tag not in entity:
        return hero
    check(entity.count(tag)==1,'Ambiguous CP hero inventory.')
    pos = entity.index(tag)
    block = entity[pos:pos+19+u32(entity,pos+15)]
    _,_,stacks = parse_stacks(block,names.__getitem__)
    amounts = Counter()
    for stack in rows_from_stacks(stacks):
        check(stack['amount']>=0,'Invalid CP stack amount.')
        amounts[stack['guid']] += stack['amount']
    hero['items'] = {name:amounts[uid] if uid else None for name,uid in items.items()}
    return hero


def classic_array(data,layout):
    stride = struct.calcsize(layout)
    check(data[:1]==b'\1' and u32(data,1)<=65536 and len(data)==5+stride*u32(data,1),'Invalid CP quest array.')
    return struct.iter_unpack(layout,data[5:])


def classic_flags(raw,pos,names,infos):
    # CP 1.75 stores a separate table after the quest manager. A missing ID differs from flag 0.
    if not infos or raw[pos:pos+3]!=b'\4\0\x37':
        return None
    size,version,count = struct.unpack_from('<IHI',raw,pos+3)
    check(version==4 and count<=65536 and size==50+count*9 and pos+7+size<=len(raw),
          'Invalid CP dialogue table.')
    flags = dict.fromkeys(infos)
    for key,kind,reserved,flag in struct.iter_unpack('<HHIB',raw[pos+13:pos+13+count*9]):
        check(kind==2 and reserved==0 and flag in (0,1),'Unsupported CP dialogue flag.')
        name = names[key].lower()
        if name in flags:
            check(flags[name] is None,'Duplicate CP dialogue ID.')
            flags[name] = flag
    return flags


def classic_record(fields,names):
    version,status = struct.unpack('<HI',fields['Status'][1])
    check(version==1,'Invalid CP quest status.')
    counters = [n for n, in classic_array(fields['DeliveryCounter'][1],'<i')]
    record = dict(status=status,counters=counters)
    if 'LogText' in fields:
        log = []
        for version,speaker,key in classic_array(fields['LogText'][1],'<HHH'):
            check(version==1,'Unsupported CP journal entry.')
            log.append(dict(speaker=names[speaker],textKey=names[key]))
        record['journal'] = log
    if 'Type' in fields:
        version,kind = struct.unpack('<HI',fields['Type'][1])
        check(version==1,'Invalid CP quest type.')
        definition = dict(Type=str(kind),ExperiencePoints=str(struct.unpack('<i',fields['ExperiencePoints'][1])[0]))
        for field in ('LogTopic','DestinationEntity'):
            key, = struct.unpack('<H',fields[field][1])
            definition[field] = names[key]
        for field in ('FinishedQuests','DeliveryEntities'):
            definition[field] = ';'.join(names[k] for k, in classic_array(fields[field][1],'<H'))
        definition['DeliveryAmounts'] = ';'.join(str(n) for n, in classic_array(fields['DeliveryAmounts'][1],'<i'))
        record['definition'] = definition
    return record


def classic_quest(raw,names,quest,infos=()):
    marker = component_tag(names,'gCQuestManager_PS')
    start = raw.find(marker)
    check(start>=0 and raw.count(marker)==1,'Missing or ambiguous CP quest manager.')
    block = raw[start:start+19+u32(raw,start+15)]
    data = properties(block,names.__getitem__)['Quests'][1]
    check(data[:1]==b'\1' and u32(data,1)<=65536,'Invalid CP quest list.')
    pos = 5
    result = None
    for _ in range(u32(data,1)):
        check(data[pos:pos+5]==b'\1\0\1S\0','Unsupported CP quest record.')
        end = pos+9+u32(data,pos+5)
        check(end<=len(data),'Truncated CP quest.')
        # Array elements omit the ten-byte component prefix consumed by properties().
        fields = properties(block[:10]+data[pos:end],names.__getitem__)
        key, = struct.unpack('<H',fields['Name'][1])
        if names[key].casefold()==quest.casefold():
            check(result is None,'Duplicate quest in CP save.')
            result = classic_record(fields,names)
            if infos:
                result['infoFlags'] = classic_flags(raw,start+len(block),names,infos)
        pos = end
    check(pos==len(data),'Unexpected CP quest data.')
    return result


def point(value):
    check(isinstance(value,(tuple,list)) and len(value)==3 and
          all(type(v) in (float,int) and abs(v)<1000000 for v in value),'Invalid XYZ.')
    return value


def adanos_data(data,identifier,quest,infos=(),items=()):
    try:
        save = json.loads(data)
    except UnicodeDecodeError:
        # A single-byte quest ID can coexist with UTF-8 Polish journal text.
        text = data.decode('utf-8-sig','surrogateescape')
        save = json.loads(re.sub(r'[\udc80-\udcff]',lambda m:chr(ord(m[0])-0xdc00),text))
    check(isinstance(save,dict) and save.get('format')=='adanos-save' and save.get('version')==3,
          'Expected Adanos save version 3.')
    content = save['content']
    stamp = datetime.strptime(save['saved_at'],'%Y-%m-%d %H:%M:%S').isoformat(' ')
    check(content['world']=='G3_World_01' and type(content['alternative_balancing'])==bool
          and all(isinstance(s,str) and s for s in
          (save['playthrough'],content['layer_hash'])),'Invalid Adanos world or session.')
    row = dict(engine='adanos',savedAt=stamp,playthrough=save['playthrough'],
               layerHash=content['layer_hash'],alternative=content['alternative_balancing'])
    if identifier:
        entry = save['world']['npcs'].get(identifier.hex())
        npc = dict(present=entry is not None,xyz=None)
        if entry is not None:
            npc['dead'] = entry.get('dead',False)
            check(type(npc['dead'])==bool,'Invalid Adanos NPC state.')
            if 'feet' in entry:
                origin = point(save['hero']['origin'])
                npc['xyz'] = [o+100*v for o,v in zip(origin,point(entry['feet']))]
        row['npc'] = npc
    if quest:
        dialogue = save['dialogue']
        xp = dialogue.get('progress',{}).get('experience')
        check(xp is None or type(xp)==int and xp>=0,'Invalid Adanos experience.')
        hero = row['hero'] = dict(experience=xp,items=None)
        if items and 'inventory' in save:
            check(isinstance(save['inventory'],list),'Invalid Adanos inventory.')
            amounts = Counter()
            for entry in save['inventory']:
                check(isinstance(entry['item'],str) and type(entry['amount'])==int and entry['amount']>=0,
                      'Invalid Adanos stack.')
                amounts[entry['item'].lower()] += entry['amount']
            hero['items'] = {name:amounts[name.lower()] for name in items}
        keys = [k for k in dialogue['quests'] if k.casefold()==quest.casefold()]
        check(len(keys)<=1,'Duplicate quest in Adanos save.')
        row['quest'] = None
        if keys:
            key = keys[0]
            entry = dialogue['quests'][key]
            record = row['quest'] = dict(status=entry['status'],counters=entry['counters'])
            if 'quest_logs' in dialogue:
                lines = dialogue['quest_logs'].get(key,[])
                check(isinstance(lines,list) and all(isinstance(line['speaker'],str) and
                      isinstance(line['text'],str) and type(line['player'])==bool for line in lines),
                      'Invalid Adanos quest log.')
                record['journal'] = [dict(speaker=line['speaker'],text=line['text'],player=line['player'])
                                     for line in lines]
            if infos:
                record['infoLists'] = {}
                for field in ('given_infos','logged_infos'):
                    if field in dialogue:
                        values = dialogue[field]
                        check(isinstance(values,list) and all(isinstance(v,str) for v in values),
                              'Invalid Adanos dialogue list.')
                        record['infoLists'][field] = sorted(set(infos).intersection(v.lower() for v in values))
    return row


def snapshot(data,identifier,quest,infos=(),hero_id=None,items=()):
    check(0<len(data)<=MAX_FILE,'Save must be between 1 byte and 32 MiB.')
    if data.startswith(b'GENOMFLE'):
        raw,names,layers = classic_data(data)
        row = dict(engine='classic')
        if identifier:
            row['npc'] = classic_position(raw,layers,identifier)
        if quest:
            row['quest'] = classic_quest(raw,names,quest,infos)
            row['hero'] = classic_hero(raw,names,layers,hero_id,items)
    else:
        row = adanos_data(data,identifier,quest,infos,items)
    if row.get('quest') is not None:
        record = row['quest']
        check(type(record['status'])==int and isinstance(record['counters'],list) and
              all(type(v)==int for v in record['counters']),'Invalid quest status or counters.')
    if identifier and row['npc']['xyz'] is not None:
        row['npc']['xyz'] = [round(v,2) for v in point(row['npc']['xyz'])]
    return row


def compare_classic(studio,quest,record):
    template = studio.rows['quest'].get(quest.lower())
    if template and 'definition' in record:
        expected = template['data']
        record['differences'] = {field:expected.get(field,'') for field,value in record['definition'].items()
                                 if value!=expected.get(field,'')}
    for line in record.get('journal',[]):
        source = studio.rows['text'].get(line['textKey'].lower())
        if source:
            line['studioText'] = source['data'][studio.audit.column]


def delivery_items(studio,quest):
    template = studio.rows['quest'].get(quest.lower())
    if not template or template['data'].get('Type') not in ('0','11'):
        return {}
    items = studio.item_guids()
    counts = Counter(items.values())
    result = {}
    for key,_ in pairs(template['data'],'DeliveryEntities','DeliveryAmounts','1'):
        uid = items.get(key)
        name = studio.rows['item'].get(key,{}).get('name',key)
        result[name] = uid if uid and counts[uid]==1 else None
    return result


def hero_deltas(rows):
    previous = None
    for row in rows:
        hero = row.get('hero')
        if hero and previous:
            if hero['experience'] is not None and previous['experience'] is not None:
                hero['experienceDelta'] = hero['experience']-previous['experience']
            if hero['items'] and previous['items']:
                hero['itemDelta'] = {key:n-previous['items'][key] for key,n in hero['items'].items()
                                     if n is not None and previous['items'][key] is not None}
        previous = hero


def path_sample(net,key,xyz):
    """Horizontal projection onto the exported corridor, retaining the floor offset."""
    x,y,z = xyz
    points = net.path_geometry(key)[0]
    radii = net.path_radii[key]
    best = None
    for i,(a,b) in enumerate(zip(points,points[1:])):
        dx,dz = b[0]-a[0],b[2]-a[2]
        if not (dx or dz):
            continue
        t = ((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz)
        if not 0<=t<=1:
            continue
        distance = math.hypot(x-a[0]-t*dx,z-a[2]-t*dz)
        if distance<=radii[i]*(1-t)+radii[i+1]*t:
            offset = y-a[1]-t*(b[1]-a[1])
            candidate = abs(offset),distance,offset
            if best is None or candidate<best:
                best = candidate
    if best is not None:
        return dict(id=guid(key),axisCm=round(best[1],1),heightDeltaCm=round(best[2],1))


def compare_navigation(studio,rows):
    base = net = studio.catalog.navigation
    plan = getattr(studio,'nav_plan',{})
    error = None
    added_paths = []
    if plan.get('native') and plan.get('links'):
        import native_navigation
        try:
            check(studio.signature==studio.catalog.signature,'XNAV · Zmienione źródła projektu.')
            report,output = native_navigation.compile_project(studio)
            net = native_navigation.exported_network(base,output)
            added_paths = [bytes.fromhex(c['id'][:32]) for c in report['connections']]
        except (ValueError,OSError,struct.error,subprocess.SubprocessError) as exc:
            error = str(exc)
    added_zones = sorted(net.zones.keys()-base.zones.keys()) if added_paths else []
    for row in rows:
        sample = row['npc']
        ref = sample.get('navReference')
        if ref:
            key = bytes.fromhex(ref['id'][:32])
            zones = ref['kind']=='zone'
            known = key in (base.zones if zones else base.paths)
            added = key in (added_zones if zones else added_paths)
            ref['match'] = 'source' if known else 'project' if added else 'unknown'
        if not sample['xyz']:
            continue
        x,_,z = sample['xyz']
        sample['zonesXZ'] = [guid(k) for k,polygon in base.zones.items() if contains(polygon,x,z)]
        if added_paths:
            sample['projectZonesXZ'] = [guid(k) for k in added_zones if contains(net.zones[k],x,z)]
            sample['projectPathsXZ'] = [dict(hit,link=i) for i,k in enumerate(added_paths,1)
                                        if (hit:=path_sample(net,k,sample['xyz']))]
    return error


def observe(studio,files,npc='',quest=''):
    npc,quest = npc.strip(),quest.strip()
    check(npc or quest,'Specify an NPC or quest ID.')
    identifier = None
    actor = None
    if npc:
        matches = [(uid,entry[2]) for uid,entry in studio.catalog.world.objects.items()
                   if entry[5]=='npc' and npc.casefold() in (uid.lower(),entry[2].casefold())]
        check(matches,'Unknown NPC in the selected world.')
        check(len(matches)==1,'Use a unique NPC GUID · '+', '.join(uid for uid,_ in matches[:5]))
        uid,name = matches[0]
        actor = dict(uid=uid,name=name)
        identifier = uuid.UUID(uid).bytes_le+bytes(4)
    infos = sorted(studio.audit.quest_infos.get(quest.lower(),())) if quest else []
    heroes = [uid for uid,entry in studio.catalog.world.objects.items() if entry[2].lower()=='pc_hero'] if quest else []
    hero_id = uuid.UUID(heroes[0]).bytes_le+bytes(4) if len(heroes)==1 else None
    items = delivery_items(studio,quest) if quest else {}
    rows = []
    for filename,data in files:
        check(len(rows)<12,'Select up to 12 saves.')
        try:
            row = snapshot(data,identifier,quest,infos,hero_id,items)
            if row['engine']=='classic' and row.get('quest') is not None:
                compare_classic(studio,quest,row['quest'])
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,struct.error,zlib.error) as error:
            raise ValueError(f'{filename} · {error}') from error
        if rows:
            prev = rows[-1]
            check(prev['engine']==row['engine'],'Compare saves from the same engine.')
            if row['engine']=='adanos':
                check(all(prev[k]==row[k] for k in ('playthrough','layerHash','alternative')),
                      'Adanos saves differ in playthrough, layers or balancing.')
        rows.append(dict(file=filename,**row))
    check(rows,'Select a save file.')
    if rows[0]['engine']=='adanos':
        rows.sort(key=lambda r:r['savedAt'])
    hero_deltas(rows)
    if actor:
        previous = None
        for row in rows:
            sample = row['npc']
            xyz = sample['xyz']
            if xyz and previous and not sample.get('dead'):
                sample['separationM'] = round(math.dist(previous,xyz)/100,3)
            previous = None if sample.get('dead') else xyz
    return dict(actor=actor,questId=quest,observations=rows,
                navigationError=compare_navigation(studio,rows) if actor else None,
                infoNames={key:studio.rows['info'][key]['name'] for key in infos},
                questInStudio=quest.lower() in studio.rows['quest'] if quest else None,
                balancingMismatch=any(r['alternative']!=studio.catalog.alternative for r in rows if 'alternative' in r),
                evidence='snapshots',routeVerified=False,installationVerified=False)
