import unittest
from itertools import product
from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QImage, QImageReader, QTransform
from orientation import orient, MAP


def decode(data):
    buf = QBuffer()
    buf.setData(data)
    buf.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buf)
    reader.setAutoTransform(True)
    return reader.read()


class OrientationTest(unittest.TestCase):
    def test_roundtrip(self):
        image = QImage(32, 24, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.red)
        image.setPixelColor(2, 4, Qt.GlobalColor.yellow)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        self.assertTrue(image.save(buf, 'JPEG'))
        original = bytes(buf.data())
        for ops in product(MAP, repeat=4):
            expected = decode(original)
            data = original
            for op in ops:
                data = orient(data, [op])
                expected = (expected.flipped(Qt.Orientation.Vertical) if op == 'flip'
                            else expected.transformed(QTransform().rotate(op)))
                self.assertEqual(decode(data), expected, str(ops))
            self.assertEqual(data, orient(original, ops))
            self.assertEqual(data[data.index(b'\xff\xda'):], original[original.index(b'\xff\xda'):])


if __name__ == '__main__':
    unittest.main()
