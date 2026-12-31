"""Gothic 3 CP 1.75 archives, text records and Genome templates."""
from collections import defaultdict
import math
import re
import struct
import time
import uuid
import zlib


def check(ok, message):
    if not ok:
        raise ValueError(message)


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def safe_path(name):
    name = name.replace('\\', '/')
    check(name and not name.startswith('/') and ':' not in name
          and '..' not in name.split('/') and '\0' not in name, f'Niepoprawna ścieżka {name}')
    return name


def archive(data):
    check(data[4:8] == b'G3V0', 'Brak nagłówka G3V0')
    offset, = struct.unpack_from('<Q', data, 24)
    check(48 <= offset < len(data), 'Uszkodzony katalog G3V0')
    pos = offset

    def number():
        nonlocal pos
        value = u32(data, pos)
        pos += 4
        return value

    def string():
        nonlocal pos
        size = number()
        if not size:
            return ''
        check(size < 32768 and pos+size < len(data) and data[pos+size] == 0, 'Błędna nazwa G3V0')
        pos += size+1
        return data[pos-size-1:pos-1].decode('latin1')

    def directory(depth):
        nonlocal pos
        check(depth < 40, 'Zbyt głęboki katalog G3V0')
        pos += 36
        string()
        for _ in range(number()):
            yield from directory(depth+1)
        for _ in range(number()):
            flags = u32(data, pos+32)
            pos += 36
            start, length, size, _, codec = struct.unpack_from('<QQQII', data, pos)
            pos += 32
            name = safe_path(string())
            string()
            check(start+length <= offset and size <= 128*1024**2 and codec in (0, 2),
                  f'Niepoprawny rozmiar lub kompresja {name}')
            yield name, start, length, size, codec, flags

    return list(directory(0))


def unpack(data, entry):
    name, start, length, size, codec, _ = entry
    raw = data[start:start+length]
    if codec:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(raw, size+1)
        check(decoder.eof, f'Błąd kompresji {name}')
    check(len(raw) == size, f'Błędna długość {name}')
    return raw


def pack(files):
    folders = defaultdict(dict)
    contents = defaultdict(list)
    payload = bytearray(48)
    now = time.time_ns()//100 + 116444736000000000

    def metadata(flags):
        return struct.pack('<3QQI', now, now, now, 0, 0x20000 | flags)

    def string(value):
        raw = value.encode('latin1')
        return struct.pack('<I', len(raw)) + raw + (b'\0' if raw else b'')

    for name, raw in sorted(files.items()):
        parent = ''
        for part in safe_path(name).split('/')[:-1]:
            child = parent + part + '/'
            folders[parent][child] = None
            parent = child
        descriptor = struct.pack('<3QII', len(payload), len(raw), len(raw), 0, 0)
        payload.extend(raw)
        contents[parent].append(metadata(32) + descriptor + string(name) + string(name))

    def folder(path):
        children = folders[path]
        return (metadata(16) + string(path) + struct.pack('<I', len(children))
                + b''.join(folder(k) for k in children)
                + struct.pack('<I', len(contents[path])) + b''.join(contents[path]))

    index = len(payload)
    payload.extend(folder(''))
    struct.pack_into('<4x4s8xI4s3Q', payload, 0, b'G3V0', 1, b'G3PD', index, index, len(payload))
    payload.extend(bytes(4))
    return bytes(payload)


LANGS = 'English Italian French German Spanish Czech Hungarian Polish Russian TRC'.split()


def table(raw):
    text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    langs = LANGS
    active = '[LocAdmin_Strings]' not in text
    for line in text.splitlines():
        if line.startswith('Languages='):
            langs = line[10:].strip(';').split(';')
        if line.startswith('['):
            active = line.strip() == '[LocAdmin_Strings]'
        key, sep, values = line.partition('=')
        if active and sep and key.strip() and not key.startswith((';', '//')):
            values = values.split(';')
            if langs != LANGS:
                values = [values[2*langs.index(lang)+j] if lang in langs and
                          2*langs.index(lang)+j < len(values) else ''
                          for lang in LANGS for j in (0, 1)]
            yield key.strip(), values + [''] * (20-len(values))


def record(raw):
    encoding = 'utf-16' if raw.startswith(b'\xff\xfe') else 'latin1'
    fields = {}
    for line in raw.decode(encoding).split('\n'):
        key, _, value = line.strip().partition('=')
        if key and not key.startswith(('[', ';', '//')):
            fields[key] = value.strip()
    return fields


def serialize(kind, fields):
    lines = ['[Quest]' if kind == 'quest' else '[Info]']
    lines.extend(k + ('='+v if v else '') for k, v in fields.items())
    return ('\r\n'.join(lines)+'\r\n').encode('latin1')


def layer_series(alternative):
    """CP 1.75 modding addendum §1.1.3. CPT and NOD require Alternative Balancing."""
    return ('pak','cpt','mod','nod') if alternative else ('pak','mod')


def genome(data):
    check(data.startswith(b'GENOMFLE'), 'Nieprawidłowy nagłówek Genome')
    end = u32(data, 10)
    check(data[end:end+5] == b'\xef\xbe\xad\xde\x01', 'Nieobsługiwana tabela Genome')
    pos = end+9
    names = []
    for _ in range(u32(data, end+5)):
        size, = struct.unpack_from('<H', data, pos)
        pos += 2
        check(pos+size <= len(data), 'Uszkodzona tabela Genome')
        names.append(data[pos:pos+size].decode('latin1'))
        pos += size
    return end, names, data[pos:]


TYPES = {'long': 'i', 'int': 'i', 'unsigned long': 'I', 'short': 'h', 'float': 'f',
         'bool': '?', 'bCString': 'H', 'bCMeshResourceString': 'H'}


class Template:
    def __init__(self, data):
        self.data = data
        self.end, self.names, self.tail = genome(data)
        check(data[14:24] == b'GENOMETP>\0', 'Wymagany szablon v62')
        count = u32(data, 27)
        check(count <= 65535, 'Za duży indeks TPLE')
        self.ids = list(struct.unpack_from(f'<{count}H', data, 31))
        self.start = s = 31+2*count
        check(data[s+4:s+10] == b'\x02\0\0\0>\0' and data[s+275:s+277] == b'>\0',
              'Wymagany szablon z dwoma nagłówkami v62')
        self.name = self.lookup(s+48)
        self.entity = self.lookup(s+315)
        self.guids = [uuid.UUID(bytes_le=data[s+i:s+i+16]) for i in (12, 279)]
        self.kind = 'npc' if 'gCNPC_PS' in self.names else 'item' if 'gCItem_PS' in self.names else 'other'
        if 'gCTreasureSet_PS' in self.names:
            self.kind = 'treasure'
        elif 'gCEnclave_PS' in self.names:
            self.kind = 'enclave'

    def lookup(self, offset):
        index, = struct.unpack_from('<H', self.data, offset)
        return self.names[self.ids[index]]

    def properties(self):
        found = {}
        for match in PROPERTY.finditer(self.data, self.start+540, self.end):
            i = match.start()
            try:
                key, kind = self.lookup(i-4), self.lookup(i-2)
            except IndexError:
                continue
            fmt = '2xi' if kind.startswith('bTPropertyContainer<enum ') else TYPES.get(kind)
            if not fmt or struct.calcsize('<'+fmt) != u32(self.data, i+2) or not key.isidentifier():
                continue
            value, = struct.unpack_from('<'+fmt, self.data, i+6)
            if fmt == 'H':
                if value >= len(self.ids):
                    continue
                value = self.lookup(i+6)
            if fmt == 'f' and not math.isfinite(value):
                continue
            label = key
            n = 1
            while label in found:
                n += 1
                label = f'{key} #{n}'
            found[label] = (value, kind, fmt, i+6)
        return found

    def edit(self, changes, clone=None, extra=None):
        data = bytearray(self.data)
        ids, names = self.ids.copy(), self.names.copy()

        def intern(value):
            if value not in names:
                names.append(value)
            idx = names.index(value)
            if idx not in ids:
                ids.append(idx)
            return ids.index(idx)

        props = self.properties()
        for key, value in changes.items():
            check(key in props, f'Nieznane pole {key}')
            old, _, fmt, offset = props[key]
            if fmt == 'H':
                check(isinstance(value, str) and '\0' not in value, key)
                value = intern(value)
            elif fmt == '?':
                check(isinstance(value, bool), key)
            else:
                value = float(value) if fmt == 'f' else int(value)
                check(math.isfinite(value), key)
            if fmt == '2xi':
                offset += 2
                fmt = 'i'
            struct.pack_into('<'+fmt, data, offset, value)

        if clone:
            name, filename, guids = clone
            for i, guid in zip((8, 275), guids, strict=True):
                offset = self.start+i
                struct.pack_into('<H16sI', data, offset+2, intern(filename), uuid.UUID(guid).bytes_le, 0)
                struct.pack_into('<H', data, offset+40, intern(name))

        check(max(len(names), len(ids)) <= 65535, 'Przekroczony limit tekstów TPLE')
        if extra and self.kind == 'treasure':
            from inventory import replace_stacks
            replace_stacks(self, data, extra['stacks'], intern)
        elif extra:
            check(self.kind == 'npc', 'Nieoczekiwane pola szablonu')
            from native import change_routines, replace_component, replace_fields, template_nav
            at, raw, fields, _ = template_nav(self)
            block = replace_fields(raw, fields, change_routines(fields, extra['routines'], intern))
            replace_component(data, self.start, at, raw, block)
        check(max(len(names), len(ids)) <= 65535, 'Przekroczony limit tekstów TPLE')
        new_end = self.end + len(data)-len(self.data)
        body = (data[:27] + struct.pack(f'<I{len(ids)}H', len(ids), *ids)
                + data[self.start:new_end])
        struct.pack_into('<I', body, 10, len(body))
        body.extend(struct.pack('<IBI', 0xdeadbeef, 1, len(names)))
        for text in names:
            raw = text.encode('latin1')
            body.extend(struct.pack('<H', len(raw)) + raw)
        body.extend(self.tail)
        return bytes(body)


PROPERTY = re.compile(b'\x1e\x00')
