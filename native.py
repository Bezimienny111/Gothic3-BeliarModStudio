"""Editable Genome property blocks shared by NPC templates and placed entities."""
from collections import defaultdict
import re
import struct
import uuid

from formats import check, genome, u32

POINTS = ('WorkingPoint', 'RelaxingPoint', 'SleepingPoint')
COMPONENTS = {'gCNavigation_PS', 'gCNPC_PS', 'gCInventory_PS', 'gCDialog_PS', 'gCEnclave_PS'}
SCALARS = {'PoliticalAlignment': 'i', 'AttitudeToPlayer2': 'i', 'PlayerFame': 'i', 'Status': 'i',
           'TradeEnabled': '?', 'TradeCategory': 'i', 'Revolution': '?', 'Raid': '?', 'Switched': '?',
           'Enclave': 'guid', **{f'TreasureSet{i}': 'text' for i in range(1, 6)}}


def guid(raw):
    return str(uuid.UUID(bytes_le=raw[:16]))


def identifier(value, old):
    check(isinstance(value, str) and str(uuid.UUID(value)) == value, 'Niepoprawny GUID punktu')
    return uuid.UUID(value).bytes_le + (old[16:] if old and guid(old) == value else bytes(4))


def properties(raw, lookup):
    check(raw[:6] == b'\x01\x00\x01\x01\x00\x01' and len(raw) == u32(raw, 15)+19, 'Nieznany komponent')
    pos = 25
    result = {}
    for _ in range(u32(raw, 21)):
        tag, kind, version, size = struct.unpack_from('<HHHI', raw, pos)
        check(version == 30 and pos+10+size <= len(raw), 'Błędna właściwość komponentu')
        result[lookup(tag)] = (pos, raw[pos+10:pos+10+size], lookup(kind))
        pos += 10+size
    return result


def routine_data(props, lookup):
    fields = (*[k+'s' for k in POINTS], 'RoutineNames')
    data = [props[k][1] for k in fields]
    n = u32(data[-1], 1)
    check(n <= 512 and all(u32(v, 1) == n and len(v) == 5+n*width
                           for v, width in zip(data, (20, 20, 20, 2))), 'Różne długości tablic rutyn')
    result = []
    for i in range(n):
        name = lookup(struct.unpack_from('<H', data[-1], 5+i*2)[0])
        result.append([name, *(guid(buf[5+i*20:25+i*20]) for buf in data[:3])])
    active = lookup(int.from_bytes(props['Routine'][1], 'little'))
    return dict(active=active, rows=result)


def change_routines(props, spec, intern):
    rows, active = spec['rows'], spec['active']
    check(0 < len(rows) <= 512 and all(len(r) == 4 and re.fullmatch(r'[\w .-]{1,100}', r[0]) for r in rows),
          'Uzupełnij nazwy i trzy punkty każdej rutyny.')
    check(len({r[0].lower() for r in rows}) == len(rows), 'Nazwy rutyn muszą być unikalne.')
    selected = next((r for r in rows if r[0] == active), None)
    check(selected is not None, 'Wybierz aktywną rutynę.')
    updates = {'Routine': struct.pack('<H', intern(active))}
    header = struct.pack('<BI', 1, len(rows))
    updates['RoutineNames'] = header+b''.join(struct.pack('<H', intern(r[0])) for r in rows)
    for i, key in enumerate(POINTS, 1):
        previous = props[key+'s'][1]
        old = {guid(previous[j:j+20]): previous[j:j+20] for j in range(5, len(previous), 20)}
        updates[key+'s'] = header+b''.join(identifier(r[i], old.get(r[i])) for r in rows)
        updates[key] = identifier(selected[i], old.get(selected[i]))
    return updates


def replace_fields(raw, props, updates):
    block = bytearray(raw)
    for key in sorted(updates, key=lambda k: props[k][0], reverse=True):
        pos, previous, _ = props[key]
        value = updates[key]
        block[pos+6:pos+10+len(previous)] = struct.pack('<I', len(value))+value
    struct.pack_into('<I', block, 15, len(block)-19)
    return bytes(block)


def template_nav(template):
    at = template.start+550
    check(template.lookup(at+6) == 'gCNavigation_PS', 'Szablon nie ma standardowego komponentu nawigacji.')
    raw = template.data[at:at+19+u32(template.data, at+15)]
    lookup = lambda i: template.names[template.ids[i]]
    props = properties(raw, lookup)
    return at, raw, props, routine_data(props, lookup)


def replace_component(data, start, at, original, block):
    check(u32(data, at-6) == len(original), 'Niespójna długość komponentu')
    struct.pack_into('<I', data, at-6, len(block))
    struct.pack_into('<I', data, start, u32(data, start)+len(block)-len(original))
    data[at:at+len(original)] = block


def read_actor(raw, start, names, *, components=COMPONENTS):
    pos = start+257
    result = {}
    for _ in range(min(128, u32(raw, start+251))):
        if raw[pos:pos+6] != b'\x01\x00\x01\x01\x00\x01':
            break
        name = names[struct.unpack_from('<H', raw, pos+6)[0]]
        size = u32(raw, pos+15)+19
        if name in components:
            result[name] = pos
        pos += size+6
    return result


def scalar_value(value, fmt, lookup):
    if fmt == 'guid':
        return guid(value)
    if fmt == 'text':
        return lookup(struct.unpack('<H', value)[0])
    return struct.unpack_from('<'+fmt, value, len(value)-struct.calcsize('<'+fmt))[0]


def actor_blocks(raw, names, components, change=None, intern=None):
    """Read settings or return replacement slices for exactly one placed entity."""
    result = {}
    changes = {}
    for name, pos in components.items():
        block = bytes(raw[pos:pos+19+u32(raw, pos+15)])
        props = properties(block, names.__getitem__)
        updates = {}
        if name == 'gCNavigation_PS':
            result['routines'] = routine_data(props, names.__getitem__)
            if change and 'routines' in change:
                updates.update(change_routines(props, change['routines'], intern))
        for key in props.keys() & SCALARS.keys():
            _, old, _ = props[key]
            fmt = SCALARS[key]
            result[key] = scalar_value(old, fmt, names.__getitem__)
            if not change or key not in change or change[key] == result[key]:
                continue
            value = change[key]
            if fmt == 'text':
                updates[key] = struct.pack('<H', intern(value))
            elif fmt == 'guid':
                updates[key] = identifier(value, old)
            else:
                check(type(value) is type(result[key]), f'Błędna wartość {key}')
                packed = struct.pack('<'+fmt, value)
                updates[key] = old[:-len(packed)]+packed
        replacement = replace_fields(block, props, updates) if updates else block
        if name == 'gCInventory_PS' and change and 'stacks' in change:
            from inventory import parse_stacks, write_stacks
            result['stacks'] = change['stacks']
            parsed = parse_stacks(block, names.__getitem__)
            replacement = write_stacks(replacement, parsed, change['stacks'], intern)
        if replacement != block:
            changes[pos] = (len(block), replacement)
    if change is not None:
        check(change.keys() <= result.keys(), 'Właściwość nie należy do tej instancji.')
        return changes
    return result


class Scene:
    def __init__(self):
        self.files = {}
        self.actors = {}
        self.by_name = defaultdict(list)
        self.points = {}
        self.inventories = {}
        self.unread = 0

    def index(self, path, source, raw, names, entities):
        from inventory import parse_stacks, rows_from_stacks
        has_inventory = 'gCInventory_PS' in names
        editable = raw[14:22] == b'GENOMEDL' and u32(raw, 39)+43 == u32(raw, 10)
        for name, xyz, p in entities:
            if not name or p+270 >= len(raw):
                continue
            uid = guid(raw[p-39:p-23])
            first = struct.unpack_from('<H', raw, p+263)[0]
            if first >= len(names):
                continue
            actor = names[first] in ('gCNavigation_PS', 'gCEnclave_PS')
            if actor or has_inventory:
                try:
                    parts = read_actor(raw, p, names)
                except (IndexError, struct.error):
                    self.unread += 1
                    continue
            if actor and parts and editable:
                self.files[path] = raw, names
                self.actors[uid] = (path, parts, name, xyz, source)
                self.by_name[name.lower()].append(uid)
            if has_inventory and 'gCInventory_PS' in parts:
                at = parts['gCInventory_PS']
                inv = raw[at:at+19+u32(raw, at+15)]
                try:
                    settings = actor_blocks(raw, names, {k: v for k, v in parts.items()
                                                        if k in ('gCInventory_PS', 'gCDialog_PS')})
                    stacks = rows_from_stacks(parse_stacks(inv, names.__getitem__)[2])
                    self.inventories[uid] = (name, xyz, path, source, settings, stacks)
                    if not actor and editable:
                        self.files[path] = raw, names
                        self.actors[uid] = (path, {'gCInventory_PS': at}, name, xyz, source)
                except (ValueError, KeyError, IndexError, struct.error):
                    self.unread += 1
            if (names[first] in ('gCAIHelper_FreePoint_PS', 'gCInteraction_PS', 'gCEnclave_PS',
                                 'gCAnchor_PS', 'gCAIHelper_PreferedPath_PS')
                    or name.lower().startswith(('g3_object_interact_', 'fp_', 'wp_'))):
                self.points[uid] = [name, xyz]

    def read(self, uid):
        path, parts, name, xyz, source = self.actors[uid]
        fields = actor_blocks(*self.files[path], parts)
        if uid in self.inventories:
            fields['stacks'] = self.inventories[uid][-1]
        return dict(id=uid, path=path, name=name, xyz=xyz, source=source, fields=fields)

    def validate(self, uid, fields):
        path, parts, *_ = self.actors[uid]
        def verify(text):
            check(isinstance(text, str) and '\0' not in text and len(text.encode('latin1')) < 65536,
                  'Niewłaściwy tekst identyfikatora')
            return 0
        actor_blocks(*self.files[path], parts, fields, verify)

    def export(self, edits, world=None):
        groups = defaultdict(list)
        poses = world.grouped() if world else {}
        for path in poses:
            groups[path] = []
        for uid, fields in edits.items():
            path, parts, *_ = self.actors[uid]
            groups[path].append((parts, fields))
        for path, group in groups.items():
            if path in poses and world.layers[path].static:
                yield path, bytes(world.layers[path].apply(poses[path]))
                continue
            raw, names = self.files[path]
            if path in poses:
                raw = world.layers[path].apply(poses[path])
            end = u32(raw, 10)
            added = []

            def intern(text):
                check(isinstance(text, str) and '\0' not in text, 'Błędny tekst')
                if text in names:
                    return names.index(text)
                if text not in added:
                    added.append(text)
                return len(names)+added.index(text)

            chunks = {}
            for parts, fields in group:
                chunks.update(actor_blocks(raw, names, parts, fields, intern))
            body = bytearray()
            old = 0
            for pos, (size, block) in sorted(chunks.items()):
                check(old <= pos and pos+size <= end, 'Konflikt komponentów świata')
                body.extend(raw[old:pos])
                body.extend(block)
                old = pos+size
            body.extend(raw[old:end])
            struct.pack_into('<I', body, 10, len(body))
            struct.pack_into('<I', body, 39, len(body)-43)
            check(len(names)+len(added) <= 65535, 'Za dużo tekstów warstwy świata')
            body.extend(struct.pack('<IBI', 0xdeadbeef, 1, len(names)+len(added)))
            tail = genome(raw)[2]
            body.extend(raw[end+9:len(raw)-len(tail)])
            for name in added:
                encoded = name.encode('latin1')
                body.extend(struct.pack('<H', len(encoded))+encoded)
            body.extend(tail)
            yield path, bytes(body)
