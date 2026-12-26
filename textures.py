"""Index the selected game's images. New terrain textures get private resource names."""
import base64
from functools import lru_cache
import hashlib
from io import BytesIO
from pathlib import Path
import re
import struct

from PIL import Image

from formats import check, genome, u32
from meshes import MeshLibrary

GRASS = 'g3_nature_ground_grass_01_a.xshmat'
GRASS_IMAGE = 'g3_nature_ground_grass_01_diffuse_01.ximg'


def resource_table(body, names, trailer=b''):
    entries = [s.encode('latin1') for s in names]
    return (bytes(body)+b'\xef\xbe\xad\xde\x01'+struct.pack('<I', len(entries))+
            b''.join(struct.pack('<H', len(s))+s for s in entries)+trailer)


def decode_image(raw):
    check(raw.startswith(b'GENOMFLE') and raw[38:43] == b'G3IMG', 'Nieobsługiwany obraz XIMG.')
    w, h = struct.unpack_from('<II', raw, 47)
    check(0 < w <= 8192 and 0 < h <= 8192 and w*h <= 16777216, 'Nieprawidłowe rozmiary obrazu.')
    codec = raw[71:75]
    if codec in (b'DXT1', b'DXT3', b'DXT5'):
        kind = {b'DXT1': 1, b'DXT3': 2, b'DXT5': 3}[codec]
        return Image.frombytes('RGBA', (w, h), raw[87:], 'bcn', (kind, codec.decode()))
    check(u32(raw, 71) in (21, 22), 'Nieznany format pikseli XIMG.')
    return Image.frombytes('RGBA', (w, h), raw[87:], 'raw', 'BGRA')


def encode_image(template, im):
    size = im.width
    header = bytearray(template[:87])
    payload = bytearray()
    for level in range(size.bit_length()):
        edge = size >> level
        buf = BytesIO()
        im.resize((edge, edge), Image.Resampling.LANCZOS).convert('RGB').save(buf, 'DDS', pixel_format='DXT1')
        payload.extend(buf.getvalue()[128:])
    for off, val in ((10, 87+len(payload)), (16, size*size*2//3), (47, size), (51, size),
                     (63, size.bit_length()), (79, size*size*2//3)):
        struct.pack_into('<I', header, off, val)
    header[71:75] = b'DXT1'
    raw = resource_table(header+payload, [])
    check(decode_image(raw).size == im.size, 'Błąd zapisu XIMG.')
    return raw


def custom_image(action):
    data = action.get('png')
    check(isinstance(data, str) and len(data) < 24*1024**2, 'Zbyt duża tekstura projektu.')
    raw = base64.b64decode(data, validate=True)
    name = 'g3s_'+hashlib.sha256(raw).hexdigest()[:20]
    check(action.get('name') == name+'.xshmat', 'Niezgodny identyfikator obrazu.')
    im = Image.open(BytesIO(raw), formats=['PNG'])
    check(im.width == im.height and im.width in (128, 256, 512, 1024, 2048), 'Obraz musi być kwadratowy, 128–2048 px.')
    im.load()
    return name, im


def image_name(path):
    return Path(path.replace('\\', '/')).stem.lower()+'.ximg'


class Textures:
    def __init__(self, catalog):
        self.images = MeshLibrary(catalog, '_compiledImage')
        self.shaders = MeshLibrary(catalog, '_compiledMaterial')
        if not hasattr(catalog, 'meshes'):
            catalog.meshes = MeshLibrary(catalog)
        meshes = catalog.meshes
        self.surfaces = {}
        for _, _, key in meshes.landscape_cells():
            collision = key[:-6]+'.xnvmsh'
            if collision not in meshes.files:
                continue
            raw = meshes.read(key)
            if not raw.startswith(b'GENOMFLE'):
                continue
            names = genome(raw)[1][5:]
            if all(s.lower() in self.surfaces for s in names):
                continue
            from landscape import parts
            names = [name for _, name, _ in parts(raw)]
            phys = meshes.read(collision)
            end, n = u32(phys, 10), u32(phys, 60)
            if n != len(names):
                continue
            for name, value in zip(names, struct.unpack_from('<'+'I'*n, phys, end-n*4)):
                self.surfaces[name.lower()] = value
        self.refs = {}
        for name in self.shaders.files:
            if not name.endswith('.xshmat'):
                continue
            raw = self.shaders.read(name)
            refs = re.findall(rb'[\w. -]+\.(?:tga|dds|ximg|bmp)', raw, re.I)
            images = list(dict.fromkeys(image_name(r.decode('latin1')) for r in refs))
            self.refs[name] = [s for s in images if s in self.images.files]
        self.thumbnail = lru_cache(maxsize=180)(self.preview)

    def index(self):
        rows = []
        for name, (path, entry) in sorted(self.images.files.items()):
            if name.endswith('.ximg'):
                rows.append([name, entry[0] if entry else path.name, path.name])
        return dict(images=rows, shaders=self.refs, surfaces=self.surfaces)

    def preview(self, name, size):
        check(size in (96, 256, 512, 1024, 2048, 0), 'Nieznany rozmiar podglądu.')
        check(name in self.images.files and name.endswith('.ximg'), 'Brak tekstury.')
        raw = self.images.read(name)
        im = decode_image(raw)
        width, height = im.size
        if size:
            im.thumbnail((size, size), Image.Resampling.LANCZOS)
        buf = BytesIO()
        im.save(buf, 'PNG')
        return dict(png=base64.b64encode(buf.getvalue()).decode(), width=width, height=height,
                    format=raw[71:75].decode('ascii', 'replace') if raw[71:73] == b'DX' else 'BGRA')

    def previews(self, names, size):
        check(isinstance(names, list) and len(names) <= (36 if size <= 256 and size else 1), 'Za dużo obrazów naraz.')
        result = {}
        for name in names:
            try:
                result[name] = self.thumbnail(name, size)
            except (ValueError, OSError, struct.error) as error:
                result[name] = dict(error=str(error))
        return result

    def custom(self, action):
        name, im = custom_image(action)
        raw = self.shaders.read(GRASS)
        end, names, tail = genome(raw)
        index = next(i for i, s in enumerate(names) if image_name(s) == GRASS_IMAGE)
        names[index] = 'Data/Materials/Images/'+name+'.tga'
        material = resource_table(raw[:end], names, tail)
        check(genome(material)[1] == names, 'Nie udało się utworzyć materiału.')
        return material, encode_image(self.images.read(GRASS_IMAGE), im)


def database(catalog):
    if not hasattr(catalog, 'textures'):
        catalog.textures = Textures(catalog)
    return catalog.textures
