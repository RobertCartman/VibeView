"""Regression coverage for the re-encoding warning after rotation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from PyQt6.QtCore import QSettings, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFileDialog
from viewer import B, Viewer


def click(choice):
    def respond():
        dialog = QApplication.activeModalWidget()
        button = dialog.defaultButton() if choice == 'png' else dialog.button(choice)
        button.click()
    QTimer.singleShot(30, respond)


def check():
    app = QApplication([])
    with TemporaryDirectory() as tmp:
        QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, tmp)
        photo = Path(tmp) / 'a.jpg'
        other = Path(tmp) / 'b.bmp'
        copy = Path(tmp) / 'copy.png'
        image = Image.new('RGB', (32, 24), 'blue')
        tags = Image.Exif()
        tags[315] = 'Test'  # Existing EXIF without orientation forces the warning.
        image.save(photo, exif=tags)
        image.save(other)
        original = photo.read_bytes()
        v = Viewer()
        v.show()
        v.open_path(photo)
        for _ in range(100):
            QTest.qWait(10)
            if not v.canvas.image.isNull():
                break
        assert v.canvas.image.width() == 32
        actions = {a.text(): a for a in v.bar.actions()}
        actions['Rotate Right'].trigger()
        click(B.Cancel)
        actions['Save'].trigger()
        assert v.dirty and photo.read_bytes() == original
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(copy), '')):
            click('png')
            actions['Save'].trigger()
        assert v.path == copy and not v.dirty
        assert QImage(str(copy)).width() == 24 and photo.read_bytes() == original
        v.select(photo, QImage(str(photo)))
        actions['Rotate Left'].trigger()
        click(B.Save)
        actions['Save'].trigger()
        assert not v.dirty and QImage(str(photo)).width() == 24
        v.select(other, QImage(str(other)))
        v.rotate(90)
        click(B.Save)
        QTimer.singleShot(90, lambda: click(B.Save))
        v.step(1)
        assert v.path == copy and not v.dirty and QImage(str(other)).width() == 24
        v.close()
        print('Rotate and save tests passed')


if __name__ == '__main__':
    check()
