"""Lossless JPEG edits for EXIF-aware readers. Leave compressed data untouched."""
from struct import pack

# Maps the original EXIF orientation (1–8) to the displayed transformation.
MAP = {90: (6, 7, 8, 5, 2, 3, 4, 1),
       -90: (8, 5, 6, 7, 4, 1, 2, 3),
       'flip': (4, 3, 2, 1, 8, 7, 6, 5)}


def orient(data, operations):
    def apply(value):
        for op in operations:
            value = MAP[op][value - 1]
        return value

    if not data.startswith(b'\xff\xd8'):
        return None
    pos = insert = 2
    while pos + 4 <= len(data) and data[pos] == 255:
        marker = data[pos+1]
        if marker == 0xda:  # Start of scan, no EXIF found. Insert a minimal IFD.
            exif = b'Exif\0\0II' + pack('<HIHHHIH2xI', 42, 8, 1, 274, 3, 1, apply(1), 0)
            return data[:insert] + b'\xff\xe1' + pack('>H', len(exif)+2) + exif + data[insert:]
        size = int.from_bytes(data[pos+2:pos+4], 'big')
        end = pos + 2 + size
        if size < 2 or end > len(data):
            return None
        if marker == 0xe0:
            insert = end
        if marker == 0xe1 and data[pos+4:pos+10] == b'Exif\0\0':
            base = pos + 10
            order = {b'II': 'little', b'MM': 'big'}.get(data[base:base+2])
            if not order:
                return None

            def number(offset, length=2):
                return int.from_bytes(data[offset:offset+length], order)

            table = base + number(base+4, 4)
            if number(base+2) != 42 or table < base+8 or table+2 > end:
                return None
            for i in range(number(table)):
                entry = table + 2 + 12*i
                if entry + 12 > end:
                    return None
                if number(entry) == 274:
                    old = number(entry+8)
                    if number(entry+2) != 3 or number(entry+4, 4) != 1 or not 1 <= old <= 8:
                        return None
                    return data[:entry+8] + apply(old).to_bytes(2, order) + data[entry+10:]
            return None  # Do not rebuild existing metadata.
        pos = end
    return None
