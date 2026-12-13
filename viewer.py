import sys
from orientation import orient
from pathlib import Path

from PyQt6.QtCore import Qt, QLocale, QFile, QIODevice, QSaveFile, QSettings, QSize
from PyQt6.QtGui import QAction, QActionGroup, QShortcut, QIcon, QPixmap, QImage, QImageWriter, QTransform
from PyQt6.QtWidgets import (QApplication, QColorDialog, QDialog, QDialogButtonBox,
    QFileDialog, QComboBox, QFormLayout, QLabel, QPlainTextEdit, QInputDialog, QMainWindow, QMessageBox, QSpinBox, QVBoxLayout, QWidget)

from canvas import Canvas
from images import ORDERS, ordered, VIDEOS, EXTENSIONS, Loader, directory

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / 'VERSION').read_text().strip()
B = QMessageBox.StandardButton
OUTPUTS = ['png', 'webp', 'jpg', 'jpeg', 'tif', 'tiff', 'bmp', 'avif', 'jxl']


class Viewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings('ImageViewer', 'ImageViewer')
        self.canvas = Canvas()
        self.video = None
        panel = QWidget()
        self.content = QVBoxLayout(panel)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(0)
        self.content.addWidget(self.canvas, 1)
        self.setCentralWidget(panel)
        self.canvas.fullscreenRequested.connect(self.fullscreen)
        self.canvas.escapeRequested.connect(self.reset_view)
        self.canvas.step.connect(self.step)
        self.canvas.edit.connect(self.edit)
        self.canvas.dropped.connect(self.open_path)
        self.canvas.cropDone.connect(lambda: self.crop.setChecked(False))
        self.loader = Loader()
        self.loader.ready.connect(self.loaded)
        self.order = self.settings.value('queueOrder', 'az')
        if self.order not in ORDERS:
            self.order = 'az'
        self.files = []
        self.index = 0
        self.dirty = False
        self.history = []
        self.full = False
        self.was_max = False
        self.actions = []
        self.build_ui()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setMinimumWidth(0)
        self.statusBar().addWidget(self.status, 1)
        self.resize(self.settings.value('size', QSize(1960, 1080), type=QSize))
        self.refresh()

    @property
    def path(self):
        return self.files[self.index] if self.files else None

    def build_ui(self):
        file = self.menuBar().addMenu('&File')
        edit = self.menuBar().addMenu('&Edit')
        view = self.menuBar().addMenu('&View')
        self.bar = bar = self.addToolBar('Image')
        bar.setMovable(False)
        bar.setIconSize(QSize(24, 24))
        bar.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)

        def action(menu, name, icon, callback, keys=(), button=True, needs=True, toggle=False):
            a = QAction(QIcon.fromTheme(icon), name, self)
            a.setShortcuts(list(keys))
            if toggle:
                a.setCheckable(True)
                a.toggled.connect(callback)
            else:
                a.triggered.connect(lambda: callback())
            self.addAction(a)
            menu.addAction(a)
            if button:
                bar.addAction(a)
            if needs:
                self.actions.append(a)
            return a

        action(file, 'Open…', 'document-open', self.choose, ['Ctrl+O'], needs=False)
        action(file, 'Save', 'document-save', self.save, ['Ctrl+S'])
        action(file, 'Save As…', 'document-save-as', self.save_as, ['Ctrl+Shift+S'])
        bar.addSeparator()
        icons = ROOT / 'Icons'
        copy = action(file, 'Copy To…', 'edit-copy', lambda: self.transfer(False))
        move = action(file, 'Move To…', 'go-next', lambda: self.transfer(True))
        # Trim the supplied PNGs' transparent margins for the small toolbar.
        for item, filename, bounds in (
                (copy, 'copyto.png', (200, 360, 870, 590)),
                (move, 'moveto.png', (235, 485, 780, 310))):
            pixmap = QPixmap(str(icons / filename))
            if pixmap.size() == QSize(1254, 1254):
                pixmap = pixmap.copy(*bounds)
            if not pixmap.isNull():
                item.setIcon(QIcon(pixmap))
        copy.setToolTip('Copy to another folder and keep the original here')
        move.setToolTip('Move to another folder and open the file there')
        trash = action(file, 'Move to Trash…', 'user-trash', self.trash, ['Del'], False)
        bar.addSeparator()
        self.file_actions = (copy, move, trash)
        self.undo = action(edit, 'Undo', 'edit-undo', self.revert, ['Ctrl+Z'])
        action(edit, 'Rotate Left', 'object-rotate-left', lambda: self.rotate(-90))
        action(edit, 'Rotate Right', 'object-rotate-right', lambda: self.rotate(90))
        action(edit, 'Flip Vertically', 'object-flip-vertical',
               lambda: self.edit(self.canvas.image.mirrored(False, True), 'flip'))
        self.crop = action(edit, 'Crop by Selection', 'transform-crop', self.cropping,
                           ['Ctrl+K'], toggle=True)
        action(edit, 'Resize…', 'transform-scale', self.resize_image)
        bar.addSeparator()
        action(edit, 'Optimize for Web…', 'internet-services', self.web)
        action(edit, 'Convert…', 'convert', self.convert)
        action(file, 'Properties', 'document-properties', self.properties, ['Alt+Return'])
        bar.addSeparator()
        self.annotate = action(edit, 'Annotate', 'draw-freehand', self.annotation,
                               ['A'], toggle=True)
        action(file, 'Quit', 'application-exit', self.close, ['Ctrl+Q'], False, False)
        action(view, 'Fullscreen', 'view-fullscreen', self.fullscreen,
               ['F', 'Return', 'Enter'], False, False)
        action(view, 'Reset View', 'zoom-fit-best', self.reset_view, (), False, False)
        QShortcut('Esc', self, activated=self.escape)
        action(view, 'Previous', 'go-previous', lambda: self.step(-1), ['Left'], False, False)
        action(view, 'Next', 'go-next', lambda: self.step(1), ['Right','Space'], False, False)
        options = self.menuBar().addMenu('&Options')
        options.addSection('Queue order')
        self.orders = QActionGroup(self)
        for key, label in ORDERS.items():
            choice = options.addAction(label)
            choice.setData(key)
            choice.setCheckable(True)
            self.orders.addAction(choice)
            choice.setChecked(key == self.order)
        self.orders.triggered.connect(self.change_order)
        help_menu = self.menuBar().addMenu('&Help')
        action(help_menu, 'About VibeView', 'help-about', self.about, button=False, needs=False)
        self.extra = [bar.addSeparator()]
        self.tools = QActionGroup(self)
        for name, icon in [('Pen','freehand'), ('Line','line'), ('Circle','ellipse'),
                           ('Rectangle','rectangle')]:
            a = bar.addAction(QIcon.fromTheme('draw-' + icon), name)
            a.setCheckable(True)
            self.tools.addAction(a)
            self.extra.append(a)
        self.tools.actions()[0].setChecked(True)
        self.tools.triggered.connect(lambda a: setattr(self.canvas, 'tool', a.text()))
        color = self.color_action = bar.addAction('Color')
        self.show_color()
        color.triggered.connect(self.pick_color)
        self.extra.append(color)
        width = QSpinBox()
        width.setRange(1, 500)
        width.setValue(self.canvas.stroke)
        width.setSuffix(' px')
        width.setToolTip('Stroke width')
        width.valueChanged.connect(lambda n: setattr(self.canvas, 'stroke', n))
        self.extra.append(bar.addWidget(width))
        self.annotation(False)

    def change_order(self, choice):
        self.order = choice.data()
        self.settings.setValue('queueOrder', self.order)
        current = self.path
        if current:
            self.files = ordered(self.files, self.order)
            self.index = self.files.index(current)
            self.refresh()
            self.preload()

    def about(self):
        QMessageBox.about(self, 'About VibeView',
                          f'<h2>VibeView</h2>Version {VERSION}<p>Vibecoded by Robert Cartman :)</p>')

    def annotation(self, on):
        if on:
            self.crop.setChecked(False)
        for a in self.extra:
            a.setVisible(on)
        self.canvas.tool = self.tools.checkedAction().text() if on else None

    def cropping(self, on):
        if on:
            self.annotate.setChecked(False)
        self.canvas.tool = 'crop' if on else None

    def show_color(self):
        swatch = QPixmap(18, 18)
        swatch.fill(self.canvas.color)
        self.color_action.setIcon(QIcon(swatch))

    def pick_color(self):
        c = QColorDialog.getColor(self.canvas.color, self)
        if c.isValid():
            self.canvas.color = c
            self.show_color()

    def fullscreen(self):
        if not self.full:
            self.window_size = self.normalGeometry().size()
        self.full = not self.full
        if self.full:
            self.was_max = self.isMaximized()
            self.annotate.setChecked(False)
            self.crop.setChecked(False)
        self.menuBar().setVisible(not self.full)
        self.bar.setVisible(not self.full)
        self.statusBar().setVisible(not self.full)
        if self.full:
            self.showFullScreen()
        elif self.was_max:
            self.showMaximized()
        else:
            self.showNormal()
        self.refresh()

    def escape(self):
        if self.canvas.zoom or self.full:
            self.reset_view()
        else:
            self.close()

    def reset_view(self):
        c = self.canvas
        if c.zoom or c.drag:
            c.reset()
        elif self.full:
            self.fullscreen()
        else:
            self.crop.setChecked(False)
            self.annotate.setChecked(False)
            c.reset()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_status()

    def update_status(self):
        text = ''
        if self.path:
            try:
                size = QLocale().formattedDataSize(self.path.stat().st_size, 1)
            except OSError:
                size = 'unavailable'
            text = f'{self.path} ({size})'
        self.status.setToolTip(text)
        self.status.setText(self.status.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideMiddle, max(1, self.width() - 48)))

    def refresh(self):
        self.update_status()
        label = f'{self.path.name}   {self.index+1} / {len(self.files)}' if self.path else ''
        self.setWindowTitle(('*' if self.dirty else '') + (label + ' — ' if label else '') + 'VibeView')
        self.canvas.caption = label if self.full else ''
        for action in self.actions:
            action.setEnabled(not self.canvas.image.isNull())
        if self.path and self.path.suffix.lower() in VIDEOS:
            for action in self.file_actions:
                action.setEnabled(True)
        self.undo.setEnabled(bool(self.history))
        self.canvas.update()

    def choose(self):
        filters = 'Images and videos (' + ' '.join('*'+x for x in sorted(EXTENSIONS)) + ');;All files (*)'
        name, _ = QFileDialog.getOpenFileName(self, 'Open Image or Video', str(self.path or ''), filters)
        if name:
            self.open_path(name)

    def open_path(self, name):
        path = Path(name).absolute()
        if not path.name.startswith('.') and self.confirm():
            self.select(path)

    def select(self, path, saved=None):
        if path.name.startswith('.'):
            return
        try:
            self.files = directory(path, self.order)
        except OSError:
            self.files = [path]
        self.index = self.files.index(path)
        self.load(saved)

    def step(self, direction):
        if len(self.files) > 1 and self.confirm():
            self.index = (self.index + direction) % len(self.files)
            self.load()

    def load(self, saved=None):
        if self.canvas.video:
            self.video.clear()
        self.history.clear()
        self.operations = ()
        self.dirty = False
        self.annotate.setChecked(False)
        self.crop.setChecked(False)
        self.canvas.reset()
        self.canvas.image = QImage()
        self.canvas.message = 'Loading…' if self.files else 'Drop an image or video here  ·  Ctrl+O to open'
        self.loader.current = None
        self.refresh()
        if saved is not None:
            self.loaded(saved, '')
        elif self.path and self.path.suffix.lower() in VIDEOS:
            if self.video is None:
                try:
                    from playback import Playback
                except ImportError:
                    self.canvas.message = 'Video playback requires python3-pyqt6.qtmultimedia.'
                    return
                self.video = Playback(self)
                self.content.addWidget(self.video)
            self.canvas.message = 'Press Play to start video'
            self.video.start(self.path)
        elif self.path:
            self.loader.request(self.path)

    def loaded(self, image, error):
        self.canvas.image = image
        if image.isNull():
            self.canvas.message = f'{self.path.name}\n{error}'
        self.refresh()
        self.preload()

    def preload(self):
        if len(self.files) > 1:
            for d in (1, -1):
                neighbor = self.files[(self.index+d) % len(self.files)]
                if neighbor.suffix.lower() not in VIDEOS:
                    self.loader.request(neighbor, True)

    def edit(self, image, op=None):
        if image.isNull():
            return self.error('Could not allocate the edited image.')
        self.history.append((self.canvas.image, self.dirty, self.operations))
        self.operations = self.operations + (op,) if op and self.operations is not None else None
        while len(self.history) > 1 and (len(self.history) > 20 or
                sum(i.sizeInBytes() for i, _, _ in self.history) > 256 * 1024**2):
            self.history.pop(0)
        if image.size() != self.canvas.image.size():
            self.canvas.reset()
        self.canvas.image = image
        self.dirty = True
        self.refresh()

    def revert(self):
        self.canvas.image, self.dirty, self.operations = self.history.pop()
        self.canvas.reset()
        self.refresh()

    def rotate(self, angle):
        self.edit(self.canvas.image.transformed(QTransform().rotate(angle)), angle)

    def resize_image(self):
        image = self.canvas.image
        dialog = QDialog(self)
        dialog.setWindowTitle('Resize proportionally')
        form = QFormLayout(dialog)
        preset = QComboBox()
        preset.addItem('Custom')
        for x, y in [(640,480), (800,600), (1024,768), (1280,720), (1920,1080),
                     (2560,1440), (3840,2160)]:
            if image.height() > image.width():
                x, y = y, x
            preset.addItem(f'{x} × {y}', (x, y))
        form.addRow('Fit within', preset)
        w, h = QSpinBox(), QSpinBox()
        for field, label, value in [(w,'Width',image.width()), (h,'Height',image.height())]:
            field.setRange(1, 100000)
            field.setValue(value)
            field.setSuffix(' px')
            form.addRow(label, field)

        def sync(field, value):
            field.blockSignals(True)
            field.setValue(round(value))
            field.blockSignals(False)

        ratio = image.width() / image.height()
        w.setMaximum(min(100000, round(100000 * ratio)))
        h.setMaximum(min(100000, round(100000 / ratio)))

        def custom(field, value):
            preset.setCurrentIndex(0)
            sync(field, value)

        def fit():
            if preset.currentData():
                x, y = preset.currentData()
                scale = min(x / image.width(), y / image.height())
                sync(w, image.width() * scale)
                sync(h, image.height() * scale)

        preset.currentIndexChanged.connect(fit)
        w.valueChanged.connect(lambda v: custom(h, v / ratio))
        h.valueChanged.connect(lambda v: custom(w, v * ratio))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec():
            if w.value()*h.value() > 128*1024**2:
                return self.error('Requested image exceeds the 128 megapixel resize limit.')
            self.edit(image.scaled(w.value(), h.value(), Qt.AspectRatioMode.IgnoreAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation))

    def error(self, text):
        QMessageBox.warning(self, 'VibeView', str(text))
        return False

    def confirm(self):
        if not self.dirty:
            return True
        choice = QMessageBox.question(self, 'Unsaved changes', f'Save changes to {self.path.name}?',
                                       B.Save | B.Discard | B.Cancel, B.Cancel)
        return choice == B.Discard or (choice == B.Save and self.save())

    def save(self):
        if not self.dirty:
            return True
        fmt = self.path.suffix[1:].lower()
        if fmt not in OUTPUTS or self.path.is_symlink():
            return self.save_as()
        if fmt in ('jpg', 'jpeg') and self.operations:
            try:
                data = orient(self.path.read_bytes(), self.operations)
            except OSError as exc:
                return self.error(exc)
            if data is not None:
                return self.write(self.path, self.canvas.image, data=data)
        if fmt != 'png':
            dialog = QMessageBox(QMessageBox.Icon.Warning, 'Save edited image',
                'Saving over the original may reduce quality or discard metadata or extra frames.',
                B.Save | B.Cancel, self)
            copy = dialog.addButton('Save As PNG…', QMessageBox.ButtonRole.ActionRole)
            dialog.setDefaultButton(copy)
            dialog.setEscapeButton(B.Cancel)
            dialog.exec()
            if dialog.clickedButton() == copy:
                return self.save_as()
            if dialog.clickedButton() != dialog.button(B.Save):
                return False
        return self.write(self.path, self.canvas.image)

    def save_as(self, fmt='png', image=None):
        target = self.path.with_suffix('.'+fmt)
        if target == self.path or image is not None:
            target = target.with_stem(target.stem + ('-web' if image is not None else '-edited'))
        name, _ = QFileDialog.getSaveFileName(self, 'Save Image', str(target), f'{fmt.upper()} (*.{fmt})')
        if not name:
            return False
        path = Path(name)
        if not path.suffix:
            path = path.with_suffix('.'+fmt)
            if path.exists():
                return self.error('File already exists. Select its full name to replace it.')
        if image is not None and path.suffix.lower() != '.webp':
            return self.error('Use a .webp extension for web export.')
        return self.write(path, image if image is not None else self.canvas.image,
                          web=image is not None)

    def write(self, path, image, web=False, data=None):
        fmt = path.suffix[1:].lower()
        if fmt not in OUTPUTS:
            return self.error('Unsupported output format.')
        out = QSaveFile(str(path))
        if not out.open(QIODevice.OpenModeFlag.WriteOnly):
            return self.error(out.errorString())
        writer = QImageWriter(out, fmt.encode())
        if fmt != 'png':
            writer.setQuality(82 if web else 100)
        if data is not None:
            if out.write(data) != len(data):
                out.cancelWriting()
                return self.error(out.errorString())
        elif not writer.write(image):
            out.cancelWriting()
            return self.error(writer.errorString())
        if not out.commit():
            return self.error(out.errorString())
        if not web:
            self.select(path, image)
        elif path == self.path:
            self.select(path)
        elif path.parent == self.path.parent and path not in self.files:
            current = self.path
            self.files = directory(current, self.order)
            self.index = self.files.index(current)
            self.refresh()
        return True

    def convert(self):
        fmt, ok = QInputDialog.getItem(self, 'Convert', 'Output format', OUTPUTS, 0, False)
        if ok:
            self.save_as(fmt)

    def web(self):
        image = self.canvas.image
        if max(image.width(), image.height()) > 1920:
            image = image.scaled(1920, 1920, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        self.save_as('webp', image)

    def transfer(self, move):
        if move and not self.confirm():
            return
        if not move and self.dirty:
            if QMessageBox.question(self, 'Copy original',
                    'Copy the file on disk without unsaved changes?', B.Yes | B.No, B.No) != B.Yes:
                return
        folder = QFileDialog.getExistingDirectory(self, 'Move To' if move else 'Copy To',
                                                   str(self.path.parent))
        if not folder:
            return
        target = Path(folder) / self.path.name
        source = QFile(str(self.path))
        operation = source.rename if move else source.copy
        if not operation(str(target)):
            return self.error(source.errorString())
        if move:
            self.select(target)

    def trash(self):
        message = f'Move {self.path.name} to the Trash?'
        if self.dirty:
            message += '\nUnsaved changes will be discarded.'
        if QMessageBox.question(self, 'Move to Trash', message, B.Yes | B.No, B.No) != B.Yes:
            return
        if not QFile.moveToTrash(str(self.path))[0]:
            return self.error('Could not move file to Trash.')
        self.files.pop(self.index)
        self.index = max(0, min(self.index, len(self.files)-1))
        self.load()

    def properties(self):
        if self.canvas.image.isNull():
            return
        image = self.canvas.image
        try:
            size = self.path.stat().st_size
        except OSError as exc:
            return self.error(exc)
        from metadata import describe
        dialog = QDialog(self)
        dialog.setWindowTitle('Properties')
        dialog.resize(600, 440)
        form = QFormLayout(dialog)
        name = QLabel(str(self.path))
        name.setWordWrap(True)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow('File', name)
        form.addRow('Size', QLabel(f'{size:,} bytes'))
        form.addRow('Image', QLabel(f'{image.width()} × {image.height()} pixels · '
                                    f'{image.depth()} bits per pixel · '
                                    f'{image.colorSpace().description() or "Untagged"}'))
        fields = QPlainTextEdit()
        fields.setReadOnly(True)
        fields.setPlainText(describe(self.path, image))
        form.addRow('Embedded metadata', fields)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        remove = buttons.addButton('Remove Metadata…', QDialogButtonBox.ButtonRole.DestructiveRole)
        if self.dirty or self.path.is_symlink() or self.path.suffix.lower() not in (
                '.jpg', '.jpeg', '.png', '.webp'):
            remove.setEnabled(False)
            form.addRow(QLabel('Save edits first. Removal supports regular JPEG, PNG and WebP files.'))
        remove.clicked.connect(dialog.accept)
        form.addRow(buttons)
        if dialog.exec():
            self.remove_metadata()

    def remove_metadata(self):
        from metadata import clean
        if QMessageBox.question(self, 'Remove Metadata',
                'Remove EXIF, GPS, IPTC, XMP and comments from this file?\n'
                'Color profiles and required orientation are preserved. This cannot be undone.',
                B.Yes | B.No, B.No) != B.Yes:
            return
        try:
            original = self.path.read_bytes()
            result = clean(original)
        except Exception as exc:
            return self.error(exc)
        if result == original:
            QMessageBox.information(self, 'Properties', 'No removable fields found.')
            return
        if self.write(self.path, self.canvas.image, data=result):
            self.load()  # Discard Qt text fields retained in the old in-memory image.

    def closeEvent(self, e):
        if not self.confirm():
            e.ignore()
            return
        self.settings.setValue('size', self.window_size if self.full else self.normalGeometry().size())
        if self.video:
            self.video.clear()
        self.loader.pool.clear()
        self.loader.pool.waitForDone()
        e.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setApplicationName('VibeView')
    app.setApplicationVersion(VERSION)
    app.setDesktopFileName('plasma-imageviewer')
    app.setWindowIcon(QIcon(str(ROOT / 'Icons' / 'appicon.png')))
    viewer = Viewer()
    viewer.show()
    if len(sys.argv) > 1:
        viewer.open_path(sys.argv[1])
    sys.exit(app.exec())
