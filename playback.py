"""One playback session per viewer, created on the first video."""
from PyQt6.QtCore import Qt, QUrl, QSize

from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoFrame, QVideoSink
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QSlider, QStyle, QToolButton, QWidget

SP = QStyle.StandardPixmap


def timestamp(ms):
    minutes, seconds = divmod(ms // 1000, 60)
    hours, minutes = divmod(minutes, 60)
    return (f'{hours}:' if hours else '') + f'{minutes:02}:{seconds:02}'


class SeekBar(QSlider):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.style().pixelMetric(QStyle.PixelMetric.PM_SliderLength)
            self.setValue(QStyle.sliderValueFromPosition(
                0, self.maximum(), round(event.position().x() - handle / 2),
                max(1, self.width() - handle), self.isRightToLeft()))
        super().mousePressEvent(event)


class Playback(QWidget):
    def __init__(self, viewer):
        super().__init__(viewer)
        self.canvas = viewer.canvas
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setMuted(True)
        self.audio.setVolume(0.7)
        self.player.setAudioOutput(self.audio)
        self.sink = QVideoSink(self)
        self.player.setVideoSink(self.sink)
        self.options = QVideoFrame.PaintOptions()
        self.sink.videoFrameChanged.connect(self.frame_changed)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        row.setSpacing(5)

        def button(label, icon, callback):
            b = QToolButton()
            b.setAutoRaise(True)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setIconSize(QSize(22, 22))
            self.describe(b, label, icon)
            b.clicked.connect(callback)
            row.addWidget(b)
            return b

        button('Previous file', SP.SP_MediaSkipBackward, lambda: viewer.step(-1))
        self.play = button('Play', SP.SP_MediaPlay, self.toggle)
        button('Stop', SP.SP_MediaStop, self.player.stop)
        button('Next file', SP.SP_MediaSkipForward, lambda: viewer.step(1))
        self.elapsed = QLabel('00:00')
        row.addWidget(self.elapsed)
        self.seek = SeekBar(Qt.Orientation.Horizontal)
        self.seek.setAccessibleName('Seek')
        self.seek.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.seek.setRange(0, 0)
        self.seek.setEnabled(False)
        row.addWidget(self.seek, 1)
        self.total = QLabel('00:00')
        row.addWidget(self.total)
        self.mute = button('Unmute', SP.SP_MediaVolumeMuted, self.toggle_mute)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setAccessibleName('Volume')
        self.volume.setRange(0, 100)
        self.volume.setValue(70)
        self.volume.setMaximumWidth(110)
        self.volume.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.volume)
        self.percent = QLabel('70%')
        self.percent.setMinimumWidth(self.fontMetrics().horizontalAdvance('100%'))
        row.addWidget(self.percent)
        self.volume.valueChanged.connect(self.set_volume)
        self.audio.mutedChanged.connect(self.update_mute)
        self.player.playbackStateChanged.connect(self.update_play)
        self.player.durationChanged.connect(self.duration)
        self.player.seekableChanged.connect(self.seek.setEnabled)
        self.player.positionChanged.connect(self.position)
        self.seek.valueChanged.connect(self.player.setPosition)
        self.player.errorOccurred.connect(self.error)

    def describe(self, button, label, icon):
        button.setIcon(self.style().standardIcon(icon))
        button.setToolTip(label)
        button.setAccessibleName(label)

    def start(self, path):
        self.canvas.video = self
        self.show()
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()

    def clear(self):
        self.canvas.video = None
        self.player.stop()
        self.player.setSource(QUrl())
        self.hide()

    def frame_changed(self, frame):
        if self.canvas.video is self:
            self.canvas.update()

    def paint(self, painter, rect):
        frame = self.sink.videoFrame()
        if not frame.isValid():
            return False
        frame.paint(painter, rect, self.options)
        return True

    def error(self, code, message):
        if self.canvas.video is self:
            self.canvas.message = message or 'Could not play this video.'
            self.canvas.update()

    def toggle(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def update_play(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.describe(self.play, 'Pause', SP.SP_MediaPause)
        else:
            self.describe(self.play, 'Play', SP.SP_MediaPlay)

    def toggle_mute(self):
        if not self.volume.value():
            self.volume.setValue(70)
            self.audio.setMuted(False)
        else:
            self.audio.setMuted(not self.audio.isMuted())

    def update_mute(self, muted):
        if muted or not self.volume.value():
            self.describe(self.mute, 'Unmute', SP.SP_MediaVolumeMuted)
        else:
            self.describe(self.mute, 'Mute', SP.SP_MediaVolume)

    def set_volume(self, value):
        self.percent.setText(f'{value}%')
        self.audio.setVolume(value / 100)
        self.update_mute(self.audio.isMuted())

    def duration(self, ms):
        self.seek.setMaximum(ms)
        self.total.setText(timestamp(ms))

    def position(self, ms):
        if not self.seek.isSliderDown():
            self.seek.blockSignals(True)
            self.seek.setValue(ms)
            self.seek.blockSignals(False)
        self.elapsed.setText(timestamp(ms))
