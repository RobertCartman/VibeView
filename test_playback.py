import os
import subprocess
import tempfile
from pathlib import Path

from PyQt6.QtCore import Qt, QSettings, QPoint, QPointF
from PyQt6.QtGui import QImage, QIcon, QWheelEvent
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtMultimedia import QMediaPlayer
from viewer import Viewer


def wait(condition):
    for _ in range(250):
        QTest.qWait(20)
        if condition():
            return
    raise AssertionError('Playback timed out')


def check():
    app = QApplication([])
    if app.platformName() == 'offscreen':
        QIcon.setThemeSearchPaths(['/usr/share/icons'])
        QIcon.setThemeName('breeze')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, tmp)
        photo = QImage(400, 300, QImage.Format.Format_RGB32)
        photo.fill(Qt.GlobalColor.red)
        photo.save(str(root / '1.png'))
        for filename in ['2.mp4', '3.mkv']:
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                            'testsrc2=size=640x360:rate=24', '-f', 'lavfi', '-i',
                            'anullsrc', '-t', '6', '-c:v', 'mpeg4', '-c:a', 'aac',
                            str(root / filename)], check=True)
        v = Viewer()
        v.resize(840, 620)
        v.show()
        v.open_path(root / '1.png')
        wait(lambda: not v.canvas.image.isNull())
        assert v.video is None
        v.step(1)
        bar = v.video
        wait(lambda: bar.player.position() > 200 and bar.sink.videoFrame().isValid())
        assert bar.isVisible() and bar.audio.isMuted() and bar.player.hasAudio()
        assert bar.seek.maximum() >= 5900 and bar.seek.isEnabled()
        assert bar.play.toolTip() == 'Pause'
        if os.getenv('PREVIEW'):
            v.grab().save(os.environ['PREVIEW'] + '/playback.png')
        def wheel(delta):
            app.sendEvent(v.canvas, QWheelEvent(QPointF(100, 100), QPointF(100, 100),
                QPoint(), QPoint(0, delta), Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.ScrollUpdate, False))
        wheel(-120)
        assert v.path.name == '3.mkv'
        wait(lambda: bar.player.position() > 100 and bar.sink.videoFrame().isValid())
        wheel(120)
        assert v.path.name == '2.mp4'
        wait(lambda: bar.player.position() > 100 and bar.sink.videoFrame().isValid())
        assert bar.volume.value() == 70 and bar.audio.isMuted()
        QTest.mouseClick(v.canvas, Qt.MouseButton.LeftButton)
        wait(lambda: bar.player.playbackState() == QMediaPlayer.PlaybackState.PausedState)
        pos = bar.player.position()
        v.orders.actions()[1].trigger()
        assert bar.player.position() == pos and v.path.name == '2.mp4'
        v.orders.actions()[0].trigger()
        QTest.mouseClick(bar.seek, Qt.MouseButton.LeftButton, pos=bar.seek.rect().center())
        wait(lambda: 2600 < bar.player.position() < 3400)
        bar.volume.setValue(32)
        assert bar.audio.isMuted()
        bar.mute.click()
        assert not bar.audio.isMuted()
        QTest.mouseClick(v.canvas, Qt.MouseButton.LeftButton)
        wait(lambda: bar.player.position() > 3500)
        QTest.mouseClick(v.canvas, Qt.MouseButton.LeftButton)
        QTest.mouseDClick(v.canvas, Qt.MouseButton.LeftButton)
        QTest.qWait(app.doubleClickInterval() + 100)
        assert bar.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        assert v.full and bar.isVisible()
        v.fullscreen()
        v.step(1)
        wait(lambda: bar.player.position() > 100 and bar.sink.videoFrame().isValid())
        assert not bar.audio.isMuted() and abs(bar.audio.volume() - .32) < .01
        wheel(-120)
        wait(lambda: not v.canvas.image.isNull())
        assert not bar.isVisible() and bar.player.source().isEmpty()
        v.step(-1)
        assert not bar.audio.isMuted()
        bar.mute.click()
        assert bar.audio.isMuted()
        bar.mute.click()
        v.close()
        other = Viewer()
        other.show()
        other.open_path(root / '2.mp4')
        assert other.video.audio.isMuted()
        other.close()
        print('Video tests passed on', app.platformName())


if __name__ == '__main__':
    check()
