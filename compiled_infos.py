"""CP 1.75 gCInfo_PS records for direct classic deployments."""
import struct

from analysis_g3 import COLUMNS
from formats import check, genome, u32
from textures import resource_table

FILENAME = 'compiledinfos_G3_World_01.bin'
TEXT = 'bCString'
STRINGS = 'bTObjArray<class bCString>'
NUMBERS = 'bTValArray<unsigned long>'
SKILL = 'eCTemplateEntityProxy'
SCRIPT = 'bTPropertyObject<class gCInfoScript_PS,class bCObjectRefBase>'
LINES = 'bTObjArray<class bTAutoPOSmartPtr<class gCInfoScriptLine_PS> >'
LINE_FIELDS = ('Command', 'Entity1', 'Entity2', 'ID1', 'ID2', 'Text')
ALIASES = {'Type':'InfoType', 'ConditionOwnerNearEntity':'CondOwnerNearEntity',
           'ConditionPlayerKnows':'CondPlayerKnows', 'ConditionItemContainer':'CondItemContainer',
           'CondSecondaryNPCStatus':'CondSecondaryNPCstates', 'ConditionPlayerKnowsNot':'CondPlayerKnowsNot'}
FIELDS = (
    ('Name', TEXT), ('SortID', 'long'), ('Owner', TEXT), ('InfoGiven', 'bool'),
    ('Parent', TEXT), ('Quest', TEXT), ('ConditionType', 'bTPropertyContainer<enum gEInfoCondType>'),
    ('Type', 'bTPropertyContainer<enum gEInfoType>'), ('GoldCost', 'long'),
    ('ConditionOwnerNearEntity', TEXT), ('ConditionPlayerKnows', STRINGS),
    ('ConditionItemContainer', TEXT), ('CondItems', STRINGS), ('CondItemAmounts', NUMBERS),
    ('CondSecondaryNPC', STRINGS), ('CondSecondaryNPCStatus', NUMBERS), ('TeachSkill', SKILL),
    ('TeachAttrib', TEXT), ('TeachAttribValue', 'long'), ('ClearChildren', 'bool'), ('Permanent', 'bool'),
    ('Folder', TEXT), ('ConditionPlayerKnowsNot', STRINGS), ('CondWearsItem', STRINGS),
    ('CondHasSkill', STRINGS), ('CondReputGroup', STRINGS), ('CondReputAmount', 'bTObjArray<unsigned long>'),
    ('CondReputRelation', STRINGS), ('CondPAL', STRINGS), ('CondPlayerPartyMember', STRINGS),
    ('SuppressLog', 'bool'), ('InfoScript', SCRIPT))
SUPPORTED = {ALIASES.get(k,k) for k,_ in FIELDS[:-1]} | set(COLUMNS)
HEADER = b'\x01\x00\x01\x01\x00\x01\0\0\x01\0\0S\0'
LINE_HEADER = b'\x01\x00\x01'


def integer(text, signed=True):
    value = int(text or '0')
    low = -2**31 if signed else 0
    check(low<=value<low+2**32, 'compiledinfos · liczba poza zakresem.')
    return struct.pack('<i' if signed else '<I',value)


def object_data(properties, trailer=b'\1\0'):
    body = struct.pack('<HI',30,len(properties))+b''.join(properties)+trailer
    return struct.pack('<HI',83,len(body))+body


class InfoTable:
    def __init__(self, raw):
        end,self.names,self.tail = genome(raw)
        self.ids = {name:i for i,name in enumerate(self.names)}
        check(raw[8:10]==raw[14:16]==b'\1\0' and self.names and self.names[0]=='gCInfo_PS'
              and len(self.ids)==len(self.names)<=65536, 'compiledinfos · nieznana tabela nazw.')
        self.header = raw[:10]
        self.rows = {}
        pos = 20
        for _ in range(u32(raw,16)):
            stop = pos+19+u32(raw,pos+15)
            check(pos+37<=stop<=end and raw[pos:pos+13]==HEADER and raw[pos+13:pos+15]==b'S\0'
                  and raw[pos+19:pos+25]==struct.pack('<HI',30,len(FIELDS)),
                  'compiledinfos · nieznana wersja dialogu.')
            tag,kind,version,size,idx = struct.unpack_from('<HHHIH',raw,pos+25)
            check(max(tag,kind,idx)<len(self.names) and self.names[tag]=='Name' and self.names[kind]==TEXT
                  and version==30 and size==2, 'compiledinfos · nieznany identyfikator dialogu.')
            key = self.names[idx].lower()
            check(key and key not in self.rows, 'compiledinfos · powtórzona nazwa · '+key)
            self.rows[key] = raw[pos:stop]
            pos = stop
        check(pos==end,'compiledinfos · nieznana długość tabeli.')

    def ref(self, value):
        if value not in self.ids:
            check(len(self.names)<65536 and len(value)<=65535,'compiledinfos · przekroczono limit tabeli nazw.')
            value.encode('latin1')
            self.ids[value] = len(self.names)
            self.names.append(value)
        return struct.pack('<H',self.ids[value])

    def prop(self, name, kind, value):
        return self.ref(name)+self.ref(kind)+struct.pack('<HI',30,len(value))+value

    def script(self, row, previous=None, baseline=None):
        columns = [row.get(k,'').split(';') for k in COLUMNS]
        count = len(columns[0]) if row.get(COLUMNS[0]) else 0
        # A text-only change should retain gestures stored solely in the compiled record.
        keep = (previous is not None and row.get(COLUMNS[0])==baseline.get(COLUMNS[0])
                and len(previous)==66+89*count and u32(previous,33)==count)
        lines = bytearray(struct.pack('<BI',1,count))
        for i in range(count):
            # CP 1.75 repeats the last element of short script columns, including an empty field.
            values = [col[min(i,len(col)-1)] for col in columns]
            props = []
            for j,(name,value) in enumerate(zip(LINE_FIELDS,values)):
                col = COLUMNS[j]
                kind = 'eCLocString' if name=='Text' else TEXT
                if keep and row.get(col,'')==baseline.get(col,''):
                    pos = 52+89*i+12*j
                    check(previous[pos:pos+10]==self.prop(name,kind,b'\0\0')[:10],
                          'compiledinfos · nieznane pole · '+name)
                    props.append(previous[pos:pos+12])
                else:
                    props.append(self.prop(name,kind,self.ref(value)))
            lines.extend(LINE_HEADER+object_data(props))
        return object_data([self.prop('InfoScriptLines',LINES,lines),
                            self.prop('CurrentScriptLine','int',integer('-1')),
                            self.prop('ScriptIsRunnig','bool',b'\0')],b'\2\0'+self.ref(''))

    def properties(self, raw):
        pos = 25
        result = {}
        for field,kind in FIELDS:
            tag,dtype,version,length = struct.unpack_from('<HHHI',raw,pos)
            end = pos+10+length
            check(self.ids.get(field)==tag and self.ids.get(kind)==dtype and version==30 and end<=len(raw)-2,
                  'compiledinfos · nieznane pole · '+field)
            result[field] = raw[pos:end]
            pos = end
        check(raw[pos:]==b'\1\0','compiledinfos · nieznane zakończenie dialogu.')
        return result

    def encode(self, row, skills, baseline=None):
        # A mod can carry script gestures in the BIN that are absent from its text source.
        original = self.properties(self.rows[row['Name'].lower()]) if baseline is not None else {}
        props = []
        for field,kind in FIELDS:
            key = ALIASES.get(field,field)
            value = row.get(key,'')
            keys = COLUMNS if kind==SCRIPT else [key]
            if baseline is not None and all(row.get(k,'')==baseline.get(k,'') for k in keys):
                props.append(original[field])
                continue
            if kind==TEXT:
                raw = self.ref(value)
            elif kind=='bool':
                check(value.lower() in ('','false','true','0','1'),'compiledinfos · '+field)
                raw = bytes([value.lower() in ('true','1')])
            elif kind=='long':
                raw = integer(value)
            elif kind.startswith('bTPropertyContainer'):
                raw = b'\1\0'+integer(value)
            elif kind==SKILL:
                skill = skills.get(value.lower())
                check(not value or skill,'compiledinfos · brak jednoznacznego GUID umiejętności · '+value)
                raw = b'\1\0\1'+skill.bytes_le+bytes(4) if value else b'\1\0\0'
            elif kind==SCRIPT:
                raw = self.script(row,original.get(field),baseline)
            else:
                items = value.split(';') if value else []
                raw = struct.pack('<BI',1,len(items))+b''.join(
                    self.ref(v) if kind==STRINGS else integer(v,False) for v in items)
            props.append(self.prop(field,kind,raw))
        return HEADER+object_data(props)

    def save(self):
        body = bytearray(self.header+struct.pack('<IHI',0,1,len(self.rows)))
        body.extend(b''.join(self.rows.values()))
        struct.pack_into('<I',body,10,len(body))
        return resource_table(body,self.names,self.tail)


def merge(raw, changes, catalog):
    result = InfoTable(raw)
    for key,change in changes.items():
        row = change['data']
        check(row['Name'].lower()==key,'compiledinfos · niezgodna nazwa.')
        check(not change.get('new') or key not in result.rows,'compiledinfos · powtórzona nazwa · '+key)
        if row.get('Deleted','').lower() in ('true','1'):
            result.rows.pop(key,None)
            continue
        original = catalog.rows['info'].get(key,{}).get('data',{})
        for k in row.keys()-SUPPORTED-{'Deleted'}:
            check(row[k]==original.get(k,''),'compiledinfos · nieznane pole · '+k)
        try:
            result.rows[key] = result.encode(row,catalog.skills,original if original and key in result.rows else None)
        except ValueError as exc:
            raise ValueError(f"{row['Name']} · {exc}") from exc
    encoded = result.save()
    verified = InfoTable(encoded)
    check(result.rows==verified.rows and result.names==verified.names,'compiledinfos · błąd weryfikacji.')
    missing = sorted(catalog.rows['info'].keys()-changes.keys()-result.rows.keys())
    return encoded,missing
