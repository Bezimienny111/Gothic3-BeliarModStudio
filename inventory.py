"""Native inventory stacks in templates and world entities."""
import struct
from formats import check, u32
from native import guid, identifier, properties, replace_fields, replace_component

RULES = ('TreasureDistribution', 'MinTransferStacks', 'MaxTransferStacks')


def inventory(template):
    at = template.start+550
    check(template.lookup(at+6) == 'gCInventory_PS', 'Nieobsługiwany układ ekwipunku')
    data = template.data[at:at+19+u32(template.data, at+15)]
    lookup = lambda i: template.names[template.ids[i]]
    return at, data, *parse_stacks(data, lookup)


def parse_stacks(data, lookup):
    fields = properties(data, lookup)
    pos = max(offset+10+len(value) for offset, value, _ in fields.values())+4
    count = u32(data, pos)
    check(count <= 10000, 'Nieprawidłowa liczba stosów')
    first = pos
    pos += 4
    stacks = []
    for _ in range(count):
        raw = data[pos:pos+19+u32(data, pos+15)]
        check(lookup(struct.unpack_from('<H', raw, 6)[0]) == 'gCInventoryStack', 'Nieznany stos')
        props = properties(raw, lookup)
        check(props['Template'][1][:3] == b'\x01\x00\x01', 'Brak referencji przedmiotu')
        stacks.append((raw, props))
        pos += len(raw)
    return first, pos, stacks


def rows_from_stacks(stacks):
    return [dict(index=i, guid=guid(f['Template'][1][3:]),
                 amount=struct.unpack('<i', f['Amount'][1])[0], quality=struct.unpack('<i', f['Quality'][1])[0])
            for i, (_, f) in enumerate(stacks)]


def stack_rows(template):
    return rows_from_stacks(inventory(template)[4])


def new_stack(intern, proxy, amount, quality):
    fields = [
        ('Amount','int',amount), ('Quality','int',quality),
        ('QuickSlot','int',b'\xff'*4), ('SortIndex','int',b'\xff'*4),
        ('Generated','bTPropertyContainer<enum gEStackType>',struct.pack('<HI', 1, 0)),
        ('Learned','bool',bytes(1)), ('ActivationCount','int',bytes(4)), ('TransactionCount','int',bytes(4)),
        ('Template','eCTemplateEntityProxy',proxy), ('Item','eCEntityProxy',b'\x01\x00\x00'),
        ('Slot','bTPropertyContainer<enum gESlot>',struct.pack('<HI', 1, 0))]
    body = struct.pack('<HI', 30, len(fields))
    for key, typ, val in fields:
        body += struct.pack('<HHHI', intern(key), intern(typ), 30, len(val))+val
    body += b'\x01\x00'
    return b'\x01\x00\x01\x01\x00\x01'+struct.pack('<HHBHHI', intern('gCInventoryStack'), 1, 0, 83, 83, len(body))+body


def replace_stacks(template, data, rows, intern):
    at, raw, first, end, stacks = inventory(template)
    block = write_stacks(raw, (first, end, stacks), rows, intern)
    replace_component(data, template.start, at, raw, block)


def write_stacks(raw, parsed, rows, intern):
    check(isinstance(rows, list) and len(rows) <= 10000, 'Przekroczony limit stosów')
    first, end, stacks = parsed
    entries = []
    for row in rows:
        index = row.get('index')
        check(type(row['amount']) is int and type(row['quality']) is int, 'Ilość i jakość wymagają liczb całkowitych.')
        if index is not None:
            check(0 <= index < len(stacks), 'Brak stosu źródłowego')
        amount = struct.pack('<i', row['amount'])
        check(row['amount'] > 0 or index is not None and stacks[index][1]['Amount'][1] == amount,
              'Nowa ilość musi być dodatnia.')
        quality = struct.pack('<i', row['quality'])
        if index is None:
            proxy = b'\x01\x00\x01'+identifier(row['guid'], None)
            entries.append(new_stack(intern, proxy, amount, quality))
        else:
            original, props = stacks[index]
            proxy = b'\x01\x00\x01'+identifier(row['guid'], props['Template'][1][3:])
            entries.append(replace_fields(original, props, dict(Template=proxy, Amount=amount, Quality=quality)))
    block = bytearray(raw[:first]+struct.pack('<I', len(entries))+b''.join(entries)+raw[end:])
    struct.pack_into('<I', block, 15, len(block)-19)
    return block
