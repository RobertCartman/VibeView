"""Read embedded fields on demand and remove descriptive data without recoding."""
from io import BytesIO
from struct import pack
from zlib import crc32

from PIL import Image, ExifTags, IptcImagePlugin


def describe(path, image):
    rows = dict.fromkeys(image.textKeys())
    for key in rows:
        rows[key] = image.text(key)

    def add(key, value):
        if isinstance(value, bytes):
            if len(value) > 65536 or key in ('MakerNote', 'ICC profile'):
                value = f'{len(value):,} bytes'
            else:
                value = value.decode('utf8', errors='replace').strip('\0')
        rows[key] = str(value)[:65536]

    try:
        with Image.open(path) as source:
            exif = source.getexif()
            for tag, value in exif.items():
                if tag not in (34665, 34853):
                    add(ExifTags.TAGS.get(tag, str(tag)), value)
            for group in (ExifTags.IFD.Exif, ExifTags.IFD.GPSInfo):
                names = ExifTags.GPSTAGS if group == ExifTags.IFD.GPSInfo else ExifTags.TAGS
                for tag, value in exif.get_ifd(group).items():
                    add(names.get(tag, str(tag)), value)
            if source.format == 'PNG':
                for key, value in source.text.items():
                    add(key, value)
            for key in ('comment', 'xmp', 'icc_profile'):
                if key in source.info:
                    add('ICC profile' if key == 'icc_profile' else key.upper(), source.info[key])
            for tag, value in (IptcImagePlugin.getiptcinfo(source) or {}).items():
                add(f'IPTC {tag}', value)
    except Exception as exc:
        # Metadata parsers can fail independently of Qt's image decoder.
        rows['Some metadata could not be read'] = str(exc)
    return '\n'.join(f'{key}    {value}' for key, value in sorted(rows.items())) or 'No embedded fields found.'


def clean(data):
    with Image.open(BytesIO(data)) as source:
        angle = source.getexif().get(274, 1)
        fmt = source.format
    orientation = b''
    if angle in range(2, 9):
        tags = Image.Exif()
        tags[274] = angle
        orientation = tags.tobytes()

    if fmt == 'JPEG':
        out = bytearray(data[:2])
        pos = 2
        while pos + 4 <= len(data) and data[pos] == 255:
            marker = data[pos+1]
            if marker == 0xda:
                return bytes(out) + data[pos:]
            size = int.from_bytes(data[pos+2:pos+4], 'big')
            end = pos + 2 + size
            if size < 2 or end > len(data):
                break
            if marker == 0xe1 and orientation and data.startswith(b'Exif\0\0', pos+4):
                out.extend(b'\xff\xe1' + pack('>H', len(orientation)+2) + orientation)
                orientation = b''
            elif marker not in (0xe1, 0xed, 0xfe):
                out.extend(data[pos:end])
            pos = end

    if fmt in ('PNG', 'WEBP'):
        png = fmt == 'PNG'
        pos = 8 if png else 12
        out = bytearray(data[:pos])
        while pos + 8 <= len(data):
            if png:
                tag = data[pos+4:pos+8]
                size = int.from_bytes(data[pos:pos+4], 'big')
                end = pos + 12 + size
            else:
                tag = data[pos:pos+4]
                size = int.from_bytes(data[pos+4:pos+8], 'little')
                end = pos + 8 + size + size % 2
            if end > len(data):
                break
            if tag in (b'eXIf', b'EXIF'):
                if orientation:
                    body = orientation[6:] if png else orientation
                    if png:
                        out.extend(pack('>I', len(body)) + tag + body + pack('>I', crc32(tag+body)))
                    else:
                        out.extend(tag + pack('<I', len(body)) + body)
            elif tag == b'VP8X' and not png and size:
                flags = data[pos+8] & ~(4 if orientation else 12)
                out.extend(data[pos:pos+8] + bytes([flags]) + data[pos+9:end])
            elif tag not in (b'iTXt', b'tEXt', b'zTXt', b'tIME', b'XMP '):
                out.extend(data[pos:end])
            pos = end
            if png and tag == b'IEND':
                return bytes(out)
            if not png and pos == len(data):
                out[4:8] = pack('<I', len(out)-8)
                return bytes(out)
    raise ValueError('Cannot safely remove metadata from this file.')
