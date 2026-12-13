import unittest
from io import BytesIO

from PIL import Image, PngImagePlugin

from metadata import clean


class MetadataTest(unittest.TestCase):
    def test_strip(self):
        for fmt in ('JPEG', 'WEBP', 'PNG'):
            with self.subTest(fmt=fmt):
                source = Image.new('RGB', (40, 30), 'yellow')
                source.putpixel((1, 2), (125, 22, 30))
                tags = Image.Exif()
                tags[274] = 6
                tags[315] = 'Private artist'
                tags[34853] = {1: 'N', 2: (10, 0, 0)}
                text = PngImagePlugin.PngInfo()
                text.add_text('Comment', 'Private text')
                buf = BytesIO()
                source.save(buf, fmt, exif=tags, pnginfo=text, xmp=b'Private XMP')
                raw = buf.getvalue()
                self.assertIn(b'Private', raw)
                result = clean(raw)
                self.assertNotIn(b'Private', result)
                with Image.open(BytesIO(result)) as after, Image.open(BytesIO(raw)) as before:
                    self.assertEqual(dict(after.getexif()), {274: 6})
                    self.assertEqual(before.tobytes(), after.tobytes())


if __name__ == '__main__':
    unittest.main()
