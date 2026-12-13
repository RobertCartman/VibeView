import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import QTimer, QPoint, QPointF, Qt, QSettings
from PyQt6.QtGui import QImage, QWheelEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox, QComboBox, QPlainTextEdit, QPushButton
from viewer import Viewer, B


def check():
    app = QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, tmp)
        photo = QImage('/usr/share/wallpapers/Autumn/contents/images/640x480.jpg')
        if photo.isNull():
            photo = QImage(640, 480, QImage.Format.Format_RGB32)
            photo.fill(Qt.GlobalColor.green)
        photo = photo.scaled(640, 480)
        for n in [1, 2, 10]:
            assert photo.save(str(root / f'photo{n}.png'))
        assert photo.save(str(root / '.hidden.png'))
        (root / '.hidden.mp4').touch()
        for timestamp, number in enumerate([2, 10, 1], 100):
            os.utime(root / f'photo{number}.png', (timestamp, timestamp))
        v = Viewer()
        v.resize(960, 680)
        v.show()
        c = v.canvas
        v.open_path(root / '.hidden.png')
        assert not v.files and c.image.isNull()
        v.open_path(root / 'photo1.png')
        v.open_path(root / '.hidden.mp4')
        assert v.path.name == 'photo1.png' and len(v.files) == 3
        def wait():
            for _ in range(200):
                QTest.qWait(10)
                if not c.image.isNull():
                    return
            raise AssertionError(c.message)
        def key(k):
            QTest.keyClick(c, k)
            QTest.qWait(60)
        def wheel(delta):
            app.sendEvent(c, QWheelEvent(QPointF(400,300), QPointF(400,300), QPoint(),
                QPoint(0,delta), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.ScrollUpdate, False))
        def drag(button=Qt.MouseButton.LeftButton):
            QTest.mousePress(c, button, pos=QPoint(320,220))
            QTest.mouseMove(c, QPoint(450,360))
            QTest.mouseRelease(c, button, pos=QPoint(450,360))
        wait()
        QTest.qWait(250)
        assert c.scale() == 1
        choices = {a.data(): a for a in v.orders.actions()}
        for order, expected in [('za', [10, 2, 1]), ('oldest', [2, 10, 1]),
                                ('newest', [1, 10, 2]), ('az', [1, 2, 10])]:
            choices[order].trigger()
            assert [p.name for p in v.files] == [f'photo{i}.png' for i in expected]
            assert v.path.name == 'photo1.png' and v.settings.value('queueOrder') == order
        assert str(v.path) + ' (' in v.status.text()
        def choose_preset():
            dialog = app.activeModalWidget()
            combo = dialog.findChild(QComboBox)
            combo.setCurrentText('1920 × 1080')
            dialog.accept()
        QTimer.singleShot(50, choose_preset)
        v.resize_image()
        v.activateWindow()
        QTest.qWait(80)
        assert (c.image.width(), c.image.height()) == (1440, 1080)
        v.undo.trigger()
        drag()
        QTest.mouseClick(c, Qt.MouseButton.RightButton)
        assert c.zoom is None and c.offset.isNull()
        key(Qt.Key.Key_Space)
        wait()
        assert v.path.name == 'photo2.png'
        wheel(-120)
        wait()
        assert v.path.name == 'photo10.png'
        key(Qt.Key.Key_Left)
        wait()
        drag()
        assert c.zoom > 1
        z = c.zoom
        wheel(120)
        assert c.zoom > z and v.index == 1
        drag(Qt.MouseButton.MiddleButton)
        key(Qt.Key.Key_Escape)
        assert c.zoom is None and c.offset.isNull()
        QTest.mouseDClick(c, Qt.MouseButton.LeftButton, pos=QPoint(2, 2))
        QTest.mouseRelease(c, Qt.MouseButton.LeftButton, pos=QPoint(2, 2))
        assert not v.full
        for expected in (True, False):
            QTest.mouseDClick(c, Qt.MouseButton.LeftButton, pos=c.rect().center())
            QTest.qWait(100)
            assert v.full == expected and not c.drag and not c.zoom
        key(Qt.Key.Key_Return)
        assert v.full and not v.bar.isVisible() and not v.statusBar().isVisible()
        QTest.qWait(300)
        if os.getenv('PREVIEW'):
            v.grab().scaledToWidth(720).save(os.environ['PREVIEW']+'/full.png')
        key(Qt.Key.Key_Escape)
        assert not v.full
        key(Qt.Key.Key_F)
        drag()
        assert c.zoom
        QTest.mouseClick(c, Qt.MouseButton.RightButton)
        assert v.full and c.zoom is None
        QTest.mouseClick(c, Qt.MouseButton.RightButton)
        assert not v.full and v.statusBar().isVisible()
        menus = {a.text().replace('&', ''): {item.text() for item in a.menu().actions()}
                 for a in v.menuBar().actions()}
        for name in ('Optimize for Web…', 'Convert…'):
            assert name in menus['Edit'] and name not in menus['File']
            assert name in [a.text() for a in v.bar.actions()]
        QTest.qWait(300)
        v.annotate.trigger()
        QTest.qWait(100)
        for a in v.tools.actions():
            a.trigger()
            drag()
            assert v.dirty
        if os.getenv('PREVIEW'):
            v.grab().save(os.environ['PREVIEW']+'/window.png')
        v.crop.trigger()
        drag()
        assert c.image.width() < 640
        v.undo.trigger()
        assert c.image.width() == 640
        v.rotate(90)
        assert c.image.width() == 480
        assert v.save()
        assert QImage(str(v.path)).width() == 480
        with patch.object(QMessageBox,'question',return_value=B.No):
            key(Qt.Key.Key_Delete)
        assert v.path.exists()
        with patch.object(QMessageBox,'question',return_value=B.Yes), patch(
                'viewer.QFile.moveToTrash',return_value=(True,'')) as trash:
            key(Qt.Key.Key_Delete)
            trash.assert_called_once_with(str(root/'photo2.png'))
        assert len(v.files)==2
        wait()
        dest = root / 'dest'
        dest.mkdir()
        original = v.path
        with patch('viewer.QFileDialog.getExistingDirectory', return_value=str(dest)):
            v.transfer(False)
        copied = dest / original.name
        assert copied.read_bytes() == original.read_bytes()
        moved = root / 'moved'
        moved.mkdir()
        with patch('viewer.QFileDialog.getExistingDirectory', return_value=str(moved)):
            v.transfer(True)
        wait()
        assert not original.exists() and v.path.parent == moved
        web = moved / 'optimized.webp'
        with patch('viewer.QFileDialog.getSaveFileName', return_value=(str(web), '')):
            v.web()
        assert QImage(str(web)).width() == 640 and len(v.files) == 2
        jpeg = moved / 'test.jpg'
        assert v.write(jpeg, c.image)
        v.rotate(-90)
        assert v.save()
        v.select(jpeg)
        wait()
        assert c.image.size() == photo.size().transposed()
        for _ in range(100):
            v.step(1)
        wait()
        assert v.path.name == 'optimized.webp'
        from PIL import Image
        exif = Image.Exif()
        exif[315] = 'Test photographer'
        Image.new('RGB', (40, 30)).save(jpeg, exif=exif)
        v.select(jpeg)
        wait()
        def remove():
            dialog = app.activeModalWidget()
            assert 'Test photographer' in dialog.findChild(QPlainTextEdit).toPlainText()
            for button in dialog.findChildren(QPushButton):
                if 'Remove Metadata' in button.text():
                    button.click()
                    return
            dialog.reject()
        for choice in (B.No, B.Yes):
            QTimer.singleShot(50, remove)
            with patch.object(QMessageBox, 'question', return_value=choice):
                v.properties()
            wait()
            assert (b'Test photographer' in jpeg.read_bytes()) == (choice == B.No)
        v.activateWindow()
        QTest.qWait(80)
        QTest.mouseClick(c, Qt.MouseButton.RightButton)
        assert v.isVisible()
        v.rotate(90)
        with patch.object(QMessageBox, "question", return_value=B.Cancel):
            key(Qt.Key.Key_Escape)
        assert v.isVisible() and v.dirty
        v.undo.trigger()
        key(Qt.Key.Key_Escape)
        assert not v.isVisible()
        print('Passed on', app.platformName())


if __name__ == '__main__':
    check()
