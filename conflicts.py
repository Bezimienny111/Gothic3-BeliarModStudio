"""Differences between successive layers in Studio load order."""
from pathlib import Path
import struct
from formats import LANGS, Template, record
from inventory import stack_rows


def differences(left, right):
    return [[key, left.get(key), right.get(key)] for key in sorted(left.keys() | right.keys())
            if left.get(key) != right.get(key)]


def values(raw, ext):
    if ext in ('.info', '.quest'):
        data = record(raw)
        return ext[1:], data.get('Name', ''), data
    if ext == '.tple':
        t = Template(raw)
        fields = {k: v[0] for k, v in t.properties().items()}
        fields.update(Name=t.name, GUID=str(t.guids[0]), EntityGUID=str(t.guids[1]))
        if t.kind == 'treasure':
            for i, stack in enumerate(stack_rows(t), 1):
                fields[f'Stos {i}'] = f"{stack['guid']} × {stack['amount']} · {stack['quality']}"
        return t.kind, t.name, fields
    return '', '', {}


def compare_file(name, before, after, source, target, mods):
    ext = Path(name).suffix.lower()
    kind = key = ''
    changes = []
    if after is None:
        status = 'Usunięcie'
    elif after == before:
        status = 'Identyczne'
    else:
        status = 'Dane binarne'
        try:
            left = values(before, ext)[2]
            kind, key, right = values(after, ext)
            changes = differences(left, right)
            if changes:
                status = 'Różne pola'
        except (ValueError, KeyError, IndexError, struct.error):
            pass
    return dict(name=name, source=source, target=target, mods=mods, status=status,
                kind=kind, key=key.lower(), changes=changes, sizes=[len(before), len(after or b'')])


def compare_text(key, previous, fields, source):
    def labels(data):
        return {(LANGS[i//2] if i//2 < len(LANGS) else str(i))+(' · audio' if i%2 else ''): value
                for i, value in enumerate(data)}
    changes = differences(labels(previous['data']), labels(fields))
    return dict(name=key, source=previous['source'], target=source, mods=bool(previous['mod']),
                status='Tłumaczenie' if changes else 'Identyczne', kind='text', key=key.lower(), changes=changes)
