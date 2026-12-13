import os
import re
from collections import OrderedDict
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QImageReader, QImage

VIDEOS = {'.mp4', '.m4v', '.mkv', '.mov', '.webm', '.avi', '.mpg', '.mpeg',
          '.mts', '.m2ts', '.ts', '.wmv', '.flv', '.ogv', '.3gp'}
EXTENSIONS = VIDEOS | {'.' + bytes(s).decode() for s in QImageReader.supportedImageFormats()}


ORDERS = {'az': 'Name (A–Z)', 'za': 'Name (Z–A)',
          'oldest': 'Date (older first)', 'newest': 'Date (newer first)'}


def ordered(paths, order):
    def natural(p):
        return [int(x) if x.isdecimal() else x for x in re.split(r'(\d+)', p.name.casefold())]

    def modified(p):
        try:
            return p.stat().st_mtime_ns
        except OSError:
            return 0

    result = sorted(paths, key=natural, reverse=order == 'za')
    if order in ('oldest', 'newest'):
        result.sort(key=modified, reverse=order == 'newest')
    return result


def directory(path, order='az'):
    with os.scandir(path.parent) as entries:
        paths = [Path(e.path) for e in entries if not e.name.startswith('.')
                 and os.path.splitext(e.name)[1].lower() in EXTENSIONS and e.is_file()]
    if not path.name.startswith('.') and path not in paths:
        paths.append(path)
    return ordered(paths, order)


class Decode(QRunnable):
    def __init__(self, key, signal):
        super().__init__()
        self.setAutoDelete(False)
        self.key, self.signal = key, signal

    def run(self):
        reader = QImageReader(str(self.key[0]))
        reader.setAutoTransform(True)
        image = reader.read()
        if not image.isNull():
            image.setDevicePixelRatio(1)
        self.signal.emit(self.key, image, reader.errorString())


class Loader(QObject):
    finished = pyqtSignal(object, QImage, str)
    ready = pyqtSignal(QImage, str)

    def __init__(self):
        super().__init__()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(3)
        self.cache = OrderedDict()
        self.pending = {}
        self.current = None
        self.finished.connect(self.receive)

    def request(self, path, preload=False):
        try:
            stat = path.stat()
            key = path, stat.st_mtime_ns, stat.st_size, stat.st_ino
        except OSError:
            key = path, None
        if not preload:
            self.current = key
            # Skip queued images that the user has already navigated past.
            for old, job in list(self.pending.items()):
                if old != key and self.pool.tryTake(job):
                    del self.pending[old]
        if key in self.cache:
            if not preload:
                self.cache.move_to_end(key)
                self.ready.emit(self.cache[key], '')
        elif key not in self.pending:
            job = Decode(key, self.finished)
            if preload:
                if not self.pool.tryStart(job):
                    return
            else:
                self.pool.start(job, 1)
            self.pending[key] = job

    @pyqtSlot(object, QImage, str)
    def receive(self, key, image, error):
        self.pending.pop(key, None)
        if not image.isNull():
            self.cache[key] = image
            while sum(i.sizeInBytes() for i in self.cache.values()) > 256 * 1024**2 or len(self.cache) > 8:
                self.cache.popitem(last=False)
        if self.current == key:
            self.ready.emit(image, error)
