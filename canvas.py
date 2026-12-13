from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget


class Canvas(QWidget):
    fullscreenRequested = pyqtSignal()
    escapeRequested = pyqtSignal()
    step = pyqtSignal(int)
    edit = pyqtSignal(QImage)
    dropped = pyqtSignal(str)
    cropDone = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.video = None
        self.video_click = QTimer(self)
        self.video_click.setSingleShot(True)
        self.video_click.timeout.connect(self.toggle_video)
        self.image = QImage()
        self.message = "Drop an image or video here  ·  Ctrl+O to open"
        self.caption = ""
        self.tool = None
        self.color = QColor("#ff5149")
        self.stroke = 5
        self.reset()

    def toggle_video(self):
        if self.video:
            self.video.toggle()

    def reset(self):
        self.video_click.stop()
        self.unsetCursor()
        self.zoom = None
        self.offset = QPointF()
        self.drag = None
        self.wheel = 0
        self.update()

    def scale(self):
        return self.zoom or min(1., self.width() / self.image.width(),
                                self.height() / self.image.height())

    def origin(self):
        return QPointF(self.width(), self.height()) / 2 + self.offset - QPointF(
            self.image.width(), self.image.height()) * (self.scale() / 2)

    def pixel(self, pos):
        return (pos - self.origin()) / self.scale()

    def focus(self, point, pos, scale):
        self.zoom = max(0.00001, min(256., scale))
        self.offset = pos - QPointF(self.width(), self.height()) / 2 + (
            QPointF(self.image.width(), self.image.height()) / 2 - point) * self.zoom
        self.update()

    def draw(self, p):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(self.color, self.stroke, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        a, b = self.points[0], self.points[-1]
        rect = QRectF(a, b).normalized()
        if self.drag == "Rectangle":
            p.drawRect(rect)
        elif self.drag == "Circle":
            p.drawEllipse(rect)
        elif self.drag == "Line":
            p.drawLine(a, b)
        elif len(self.points) == 1:
            p.drawPoint(a)
        else:
            p.drawPolyline(self.points)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#090a0d" if self.caption else "#17191d"))
        center = Qt.AlignmentFlag.AlignCenter
        if self.video and self.video.paint(p, QRectF(self.rect())):
            self.draw_caption(p)
            return
        if self.image.isNull():
            p.setPen(QColor("#c1c6ce"))
            p.drawText(self.rect(), center | Qt.TextFlag.TextWordWrap, self.message)
            return
        p.save()
        p.translate(self.origin())
        s = self.scale()
        p.scale(s, s)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, s < 3)
        p.drawImage(QPointF(), self.image)
        if self.drag and self.drag != "pan":
            p.setClipRect(self.image.rect())
            if self.drag in ("zoom", "crop"):
                box = QRectF(self.points[0], self.points[-1]).normalized()
                p.fillRect(box, QColor(55, 168, 255, 50))
                p.setPen(QPen(QColor("#57bdff"), 1.5 / s))
                p.drawRect(box)
            else:
                self.draw(p)
        p.restore()
        self.draw_caption(p)

    def draw_caption(self, p):
        center = Qt.AlignmentFlag.AlignCenter
        if self.caption:
            text = p.fontMetrics().elidedText(self.caption, Qt.TextElideMode.ElideMiddle,
                                              max(1, self.width() - 48))
            box = p.fontMetrics().boundingRect(text).adjusted(-12, -6, 12, 6)
            box.moveCenter(self.rect().center())
            box.moveBottom(self.height() - 18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 135))
            p.drawRoundedRect(QRectF(box), 6, 6)
            p.setPen(QColor(255, 255, 255, 205))
            p.drawText(box, center, text)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and (self.video or (
                not self.image.isNull() and QRectF(self.image.rect()).contains(self.pixel(e.position())))):
            self.drag = None
            self.video_click.stop()
            self.fullscreenRequested.emit()
        else:
            super().mouseDoubleClickEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.RightButton:
            self.escapeRequested.emit()
        elif self.video and e.button() == Qt.MouseButton.LeftButton:
            # Wait out the second click so fullscreen never toggles playback.
            self.video_click.start(QApplication.doubleClickInterval())
        elif self.image.isNull():
            return
        elif e.button() == Qt.MouseButton.MiddleButton:
            self.drag = "pan"
            self.start = e.position() - self.offset
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif e.button() == Qt.MouseButton.LeftButton:
            self.drag = self.tool or "zoom"
            self.points = [self.pixel(e.position())]

    def mouseMoveEvent(self, e):
        if self.drag == "pan":
            self.offset = e.position() - self.start
        elif self.drag:
            self.points.append(self.pixel(e.position()))
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.drag:
            return
        self.mouseMoveEvent(e)
        if self.drag in ("crop", "zoom"):
            box = QRectF(self.points[0], self.points[-1]).normalized().intersected(
                QRectF(self.image.rect()))
            if min(box.width(), box.height()) * self.scale() >= 3:
                if self.drag == "zoom":
                    self.focus(box.center(), QPointF(self.width(), self.height()) / 2,
                               min(self.width() / box.width(), self.height() / box.height()))
                else:
                    self.edit.emit(self.image.copy(box.toAlignedRect()))
                    self.cropDone.emit()
        elif self.drag != "pan":
            result = self.image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            painter = QPainter(result)
            if self.drag == "Pen" and self.points.count(self.points[0]) == len(self.points):
                self.points = self.points[:1]
            self.draw(painter)
            painter.end()
            self.edit.emit(result)
        self.drag = None
        self.unsetCursor()
        self.update()

    def wheelEvent(self, e):
        delta = e.angleDelta().y() or e.pixelDelta().y()
        if self.zoom:
            self.focus(self.pixel(e.position()), e.position(),
                       self.zoom * 1.2 ** max(-5, min(5, delta / 120)))
        else:
            self.wheel += -delta
            if abs(self.wheel) >= 120:
                self.step.emit(1 if self.wheel > 0 else -1)
                self.wheel = 0

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.dropped.emit(e.mimeData().urls()[0].toLocalFile())
        e.acceptProposedAction()
