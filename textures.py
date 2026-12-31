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


def decode_image(raw,level=0):
    check(raw.startswith(b'GENOMFLE') and raw[38:43] == b'G3IMG', 'Nieobsługiwany obraz XIMG.')
    w, h = struct.unpack_from('<II', raw, 47)
    check(0 < w <= 8192 and 0 < h <= 8192 and w*h <= 16777216, 'Nieprawidłowe rozmiary obrazu.')
    check(type(level)==int and 0<=level<max(w,h).bit_length() and
          (level==0 or level<u32(raw,63)), 'XIMG · invalid mip level.')
    codec = raw[71:75]
    kind = {b'DXT1': 1, b'DXT3': 2, b'DXT5': 3}.get(codec)
    check(kind or u32(raw,71) in (21,22), 'Nieznany format pikseli XIMG.')
    start = 87
    for i in range(level+1):
        # Even a 1 x 1 compressed mip occupies a whole 4 x 4 block.
        size = ((w+3)//4)*((h+3)//4)*(8 if kind==1 else 16) if kind else w*h*4
        if i<level:
            start += size
            w,h = max(1,w//2),max(1,h//2)
    check(start+size<=u32(raw,10)<=len(raw),'XIMG · truncated mip level.')
    pixels = raw[start:start+size]
    if kind:
        return Image.frombytes('RGBA', (w, h), pixels, 'bcn', (kind, codec.decode()))
    return Image.frombytes('RGBA', (w, h), pixels, 'raw', 'BGRA')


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


def material_blend(raw):
    """Return the serialized eEShaderMaterialBlendMode, including masked and invisible shaders."""
    return _material(raw)


def material_shadow_mode(raw):
    """Distinguish a connected opacity input from ordinary mode 0 for the XLMP preview."""
    return _material(raw,shadow=True)


def material_mask(raw):
    """Follow a direct diffuse sampler only when the shader has no separate opacity input."""
    return _material(raw,sampler_mode=1)


def material_blend_image(raw):
    """Direct diffuse image of an AlphaBlend shader without a separate opacity input."""
    return _material(raw,sampler_mode=2)


def _material(raw,*,sampler_mode=None,shadow=False):
    indexed = raw.startswith(b'GENOMFLE')
    if indexed:
        end,names,_ = genome(raw)
    elif raw.startswith(b'\1\0\1\1\0\1\x1b\0eCResourceShaderMaterial_PS'):
        end = len(raw)
    else:
        return None

    def string(data,pos):
        n, = struct.unpack_from('<H',data,pos)
        pos += 2
        if indexed:
            return names[n],pos
        check(pos+n<=len(data),'XSHMAT · truncated string.')
        return data[pos:pos+n].decode('latin1'),pos+n

    def component(start):
        check(raw[start:start+6]==b'\1\0\1\1\0\1','XSHMAT · invalid component.')
        kind,pos = string(raw,start+6)
        # A mod may retain the original class version while using newer serialization.
        class_version,version,size = struct.unpack_from('<HHI',raw,pos+3)
        pos += 11
        stop = pos+size
        check(class_version in (1,81,82,83) and version in (1,81,82,83),
              'XSHMAT · unknown component layout.')
        if kind in ('eCResourceShaderMaterial_PS','eCShaderDefault','eCShaderSkin','eCShaderLeaf'):
            check(stop==end,f'XSHMAT · {kind} · declared end {stop}, actual end {end}.')
        check(stop<=end,'XSHMAT · component exceeds material size.')
        if version==1:
            _,pos = string(raw,pos)
        if version<=81:
            pos += 20  # Legacy component ID.
        check(pos+6<=stop and raw[pos:pos+2]==b'\x1e\0','XSHMAT · invalid property table.')
        count = u32(raw,pos+2)
        pos += 6
        fields = {}
        for _ in range(count):
            key,pos = string(raw,pos)
            typ,pos = string(raw,pos)
            rev,length = struct.unpack_from('<HI',raw,pos)
            pos += 6
            check(rev==30 and pos+length<=stop and key not in fields,'XSHMAT · invalid property.')
            fields[key] = (raw[pos:pos+length],typ)
            pos += length
        return kind,fields,raw[pos:stop],stop

    root,_,body,_ = component(14 if indexed else 0)
    if (root!='eCResourceShaderMaterial_PS' or
            body[:8] not in (b'\x40\0\x1e\0\x3c\0\0\0',b'\x40\0\x1e\0\x38\0\0\0',b'\1\0\x1e\0\x2c\0\0\0')):
        return None
    shader,props,body,_ = component(end-len(body)+8)
    mode = props.get('BlendMode')
    if (not mode or mode[1]!='bTPropertyContainer<enum eEShaderMaterialBlendMode>' or
            len(mode[0])!=6 or mode[0][:2]!=b'\1\0'):
        return None
    blend = u32(mode[0],2)
    opacity = shadow and blend==0 and shader=='eCShaderDefault' and body[:2]==b'\2\0'
    if sampler_mode is None and not opacity:
        return blend
    mask = props.get('MaskReference')
    if not opacity and (blend!=sampler_mode or (blend==1 and (not mask or mask[1]!='char' or len(mask[0])!=1))):
        return None
    # Each input is a component selector and a GUID. Only the low byte of its validity field is defined.
    inputs = {('eCShaderDefault',1):6,('eCShaderDefault',2):7,('eCShaderSkin',2):7,('eCShaderLeaf',1):4}
    version, = struct.unpack_from('<H',body)
    count = inputs.get((shader,version))
    if not count or len(body)<2+24*count+44:
        return None
    if opacity:
        if body[46]==0:
            return blend
        if body[46]!=1 or u32(body,26) not in (0,5) or not any(body[30:46]):
            return None
        token = body[30:46]
    else:
        if u32(body,2)!=0 or body[22]!=1 or (shader!='eCShaderLeaf' and body[46]!=0):
            return None
        token = body[6:22]
    base = 2+24*count
    if body[base:base+4]!=b'\1\0\1\0':
        return None
    pos = end-len(body)+base+44
    path = None
    opacity_found = False
    for _ in range(u32(body,base+40)):
        kind,fields,node,pos = component(pos)
        # Shader elements end with a token and a 16-byte editor rectangle.
        if len(node)<36 or node[-36:-20]!=token or node[-20]!=1:
            continue
        if opacity:
            if opacity_found:
                return None
            if kind=='eCColorSrcConstant':
                alpha,typ = fields.get('Alpha',(b'',None))
                if typ!='float' or len(alpha)!=4 or not 0<=struct.unpack('<f',alpha)[0]<1:
                    return None
            elif kind not in ('eCColorSrcSampler','eCColorSrcCombiner'):
                return None
            opacity_found = True
            continue
        if path is not None or kind!='eCColorSrcSampler' or len(node)!=70 or node[30:34]!=b'\1\0\1\0':
            return None
        # Version 1, vertex UV 0, no linked UV transformation.
        if node[:6]!=b'\1\0\0\0\0\0' or node[22]:
            return None
        for key,value in (('TexRepeatU',b'\1\0\0\0\0\0'),('TexRepeatV',b'\1\0\0\0\0\0'),('AnimationSpeed',bytes(4))):
            if key not in fields and not indexed:
                continue  # Old samplers omit defaults. Assume a static repeating image in the trial.
            if key not in fields or fields[key][0]!=value:
                return None
        image = fields.get('ImageFilePath')
        if not image or image[1]!='bCImageResourceString':
            return None
        path,used = string(image[0],0)
        if used!=len(image[0]):
            return None
    if not indexed and shader=='eCShaderDefault' and version==1:
        # Older plant and LOD materials have a fixed-size trailer after the node list.
        if end-pos==1072 and raw[pos:pos+6]==b'\1\0\1\0\1\0':
            pos += 1072
    if opacity:
        return 'Opacity' if opacity_found and pos==end else None
    if pos==end and path and path.lower().endswith(('.tga','.ximg','.dds')):
        return (image_name(path),mask[0][0]) if blend==1 else image_name(path)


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
