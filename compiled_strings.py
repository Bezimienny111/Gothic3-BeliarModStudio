"""Patch the active CP 1.75 stringtable.bin for a local classic deployment."""
import struct

from formats import LANGS, check, genome, table, u32
from textures import resource_table


def parse(raw):
    end,names,tail = genome(raw)
    check(raw[14:17]==b'\1\0\1' and 0<u32(raw,17)<=len(LANGS) and len(names)<=65536,
          'stringtable.bin · nieznany nagłówek.')
    pos = 21
    blocks = {}
    for _ in range(u32(raw,17)):
        lang,version,copy,flag,count = struct.unpack_from('<HHHBI',raw,pos)
        check(lang==copy and version==2 and flag==1 and lang<len(names) and names[lang] in LANGS
              and names[lang] not in blocks and count<=65536,'stringtable.bin · błędna sekcja języka.')
        header = raw[pos:pos+7]
        pos += 11
        entries = {}
        for _ in range(count):
            key,version,length = struct.unpack_from('<HHH',raw,pos)
            audio = pos+6+length
            size, = struct.unpack_from('<H',raw,audio)
            stop = audio+2+size
            check(key<len(names) and version==1 and length%2==size%2==0 and stop<=end
                  and key not in entries,'stringtable.bin · nieprawidłowy wpis.')
            entries[key] = raw[pos:stop]
            pos = stop
        blocks[names[lang]] = header,entries
    check(end-pos==13,'stringtable.bin · nieznane zakończenie.')
    return names,blocks,raw[pos:end],tail


def encoded(value):
    binary = value.encode('utf-16le')
    check(len(binary)<=65535,'stringtable.bin · zbyt długi tekst.')
    return struct.pack('<H',len(binary))+binary


def merge(raw,patch):
    """Keep unknown fields and key IDs stable, replacing only the project's rows."""
    names,blocks,footer,tail = parse(raw)
    keys = {}
    for i,name in enumerate(names):
        lower = name.lower()
        keys[lower] = i if lower not in keys else None
    for name,values in table(patch):
        lower = name.lower()
        if lower not in keys:
            check(len(names)<65536,'stringtable.bin · brak miejsca na klucz.')
            keys[lower] = len(names)
            names.append(name)
        key = keys[lower]
        check(key is not None,'stringtable.bin · niejednoznaczny klucz · '+name)
        for i,lang in enumerate(LANGS):
            text,audio = values[i*2:i*2+2]
            if lang not in blocks:
                check(not text and not audio,'stringtable.bin · brak sekcji · '+lang)
                continue
            entries = blocks[lang][1]
            if text or audio:
                entries[key] = struct.pack('<HH',key,1)+encoded(text)+encoded(audio)
            else:
                entries.pop(key,None)
    body = bytearray(raw[:21])
    for header,entries in blocks.values():
        body.extend(header+struct.pack('<I',len(entries)))
        body.extend(b''.join(entries.values()))
    body.extend(footer)
    struct.pack_into('<I',body,10,len(body))
    result = resource_table(body,names,tail)
    check(parse(result)==(names,blocks,footer,tail),'stringtable.bin · błąd weryfikacji.')
    return result
