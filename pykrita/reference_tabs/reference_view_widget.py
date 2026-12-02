# SPDX-FileCopyrightText: 2022 Freya Lupen <penguinflyer2222@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later

try:
    from PyQt6.QtCore import Qt, QPointF, QRectF
    from PyQt6.QtGui import QImage, QPixmap, QPalette, QPainter, QCursor, QIcon
    from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout,
                                QSpinBox, QToolButton, QPushButton,
                                QColorDialog, QDialog,
                                QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
                                QApplication)
    # typedefs
    #from typing import TYPE_CHECKING
    if True:#TYPE_CHECKING or IS_KRITA: # why in Krita??
        from PyQt6.QtCore import QPoint, QSize
        from PyQt6.QtGui import QColor, QMouseEvent, QKeyEvent
        from PyQt6.QtWidgets import QScrollBar
except(ImportError):
    from PyQt5.QtCore import Qt, QPointF, QRectF
    from PyQt5.QtGui import QImage, QPixmap, QPalette, QPainter, QCursor, QIcon
    from PyQt5.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout,
                                QSpinBox, QToolButton, QPushButton,
                                QColorDialog, QDialog,
                                QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
                                QApplication)
    # typedefs
    #from typing import TYPE_CHECKING
    if True:#TYPE_CHECKING or IS_KRITA: # why in Krita??
        from PyQt5.QtCore import QPoint, QSize
        from PyQt5.QtGui import QColor, QMouseEvent, QKeyEvent
        from PyQt5.QtWidgets import QScrollBar
from math import radians, sin, cos
from enum import IntEnum
import os
 
# Zoom percent constants
MAX_ZOOM = 800
MIN_ZOOM = 10
ZOOM_STEP = 10
WHEEL_ZOOM_FACTOR = 1.4

IS_KRITA = False
try:
    from krita import Krita
    IS_KRITA = True
except(ImportError):
    pass


useAngleSelector = False
if IS_KRITA:
    # AngleSelector is available in 5.3 and later
    try:
        from krita import AngleSelector
        useAngleSelector = True
    except:
        pass

    from krita import Krita, ManagedColor

class FitSetting(IntEnum):
    FitPage = 1
    FitWidth = 2
    FitHeight = 3
    FitFullsize = 4

class ScaleSetting(IntEnum):
    ScaleSmooth = 1
    ScaleSharp = 2

class ImageView(QGraphicsView):
    def __init__(self, parent=None, flags=None):
        super().__init__(parent)

    # Just here to give the input events to the correct place
    def keyReleaseEvent(self, event):
        self.parent().keyReleaseEvent(event)
    def mousePressEvent(self, event):
        self.parent().mousePressEvent(event)
    def mouseMoveEvent(self, event):
        self.parent().mouseMoveEvent(event)
    def mouseReleaseEvent(self, event):
        self.parent().mouseReleaseEvent(event)
    def wheelEvent(self, event):
        # Remember the scene point under the cursor, then move the scrollbars
        # after zooming so that exact point stays under the cursor.
        if hasattr(event, "position"):
            cursorPos = event.position().toPoint()
        else:
            cursorPos = event.pos()
        scenePos = self.mapToScene(cursorPos)
        self.parent().wheelEvent(event)

        pointAfterZoom = self.mapFromScene(scenePos)
        offset = pointAfterZoom - cursorPos
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() + offset.x())
        self.verticalScrollBar().setValue(
            self.verticalScrollBar().value() + offset.y())

    def getColorAt(self, pos: QPoint):
        paintDevice = QImage(self.size(), QImage.Format.Format_ARGB32)
        painter = QPainter(paintDevice)
        self.render(painter)

        # End painter, otherwise:
        # "QPaintDevice: Cannot destroy paint device that is being painted"
        painter.end()

        return paintDevice.pixelColor(pos)

class ReferenceViewWidget(QWidget):

    def __init__(self, parent=None, flags=None):

        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)

        # variables
        self.previous_scale_factor: float = 1.0
        self.zoomMode: bool = False
        self.panMode: bool = False
        self.rotateMode: bool = False
        self.dragPanMode: bool = False
        self.prevMousePos: QPoint | None = None
        self.fitSetting: int = FitSetting.FitPage
        self.scalingMode: int = 1
        self.isSamplingColor: bool = False
        # Mirror View belongs to Krita's canvas, while the mirror buttons
        # below control this reference independently. Keep both states so
        # toggling either one doesn't overwrite the other.
        self.canvasMirrorX: bool = False
        self.canvasMirrorY: bool = False

        # Layout init:
        # - image
        # Custom class for a hacky way to make sure input events are sent to the right place
        self.view = ImageView(self) #QGraphicsView()
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Disabling interactive mode prevents it from taking the drop events
        self.view.setInteractive(False)
        self.scene = QGraphicsScene()
        self.view.setScene(self.scene)
        self.imageItem = QGraphicsPixmapItem()
        self.scene.addItem(self.imageItem)

        # For consistency with previous plugin behavior;
        # otherwise defaults to the base color.
        self.setBackgroundColor(QApplication.instance().palette().window().color())

        # - zoom level
        self.zoomSpinBox = QSpinBox()
        self.zoomSpinBox.setRange(MIN_ZOOM, MAX_ZOOM)
        self.zoomSpinBox.setSingleStep(ZOOM_STEP)
        self.zoomSpinBox.setSuffix("%")
        self.zoomSpinBox.setValue(99) # workaround to make sure 100% mode gets initialized properly
        self.zoomSpinBox.setToolTip("Zoom")
        self.zoomSpinBox.valueChanged.connect(self.reloadTransformsAfterZoom)

        # - page fit status
        self.fitButton = QToolButton()
        if IS_KRITA:
            self.fitButton.setIcon(Krita.instance().icon("zoom-fit"))
        else:
            self.fitButton.setText("F")
        self.fitButton.setToolTip("Fit to page")
        self.fitButton.setCheckable(True)
        self.fitButton.setChecked(False)
        self.fitButton.toggled.connect(self.enactFit)

        # - hmirrored status
        self.hMirrorButton = QToolButton()
        if IS_KRITA:
            self.hMirrorButton.setIcon(Krita.instance().icon("transform_icons_mirror_x"))
        else:
            self.hMirrorButton.setText("H")
        self.hMirrorButton.setToolTip("Horizontal mirroring")
        self.hMirrorButton.setCheckable(True)
        self.hMirrorButton.setChecked(False)
        self.hMirrorButton.toggled.connect(self.reloadTransformsPreservingFit)

        # - vmirrored status
        self.vMirrorButton = QToolButton()
        if IS_KRITA:
            self.vMirrorButton.setIcon(Krita.instance().icon("transform_icons_mirror_y"))
        else:
            self.vMirrorButton.setText("V")
        self.vMirrorButton.setToolTip("Vertical mirroring")
        self.vMirrorButton.setCheckable(True)
        self.vMirrorButton.setChecked(False)
        self.vMirrorButton.toggled.connect(self.reloadTransformsPreservingFit)

        # - rotate status
        if useAngleSelector:
            self.rotateSelector = AngleSelector()
            self.rotateSelector.setFlipOptionsMode("ContextMenu")
            self.rotateSelector.angleChanged.connect(self.reloadTransformsPreservingFit)
        else:
            self.rotateSpinBox = QSpinBox()
            self.rotateSpinBox.setRange(0,360)
            self.rotateSpinBox.setSingleStep(90)
            self.rotateSpinBox.setSuffix("°")
            self.rotateSpinBox.setValue(0)
            self.rotateSpinBox.setWrapping(True)
            self.rotateSpinBox.setToolTip("Rotation")
            self.rotateSpinBox.valueChanged.connect(self.enactRotation)

        self.centerButton = QPushButton()
        self.centerButton.setToolTip("Center view")
        self.centerButton.pressed.connect(self.centerScrollbars)
        self.view.horizontalScrollBar().rangeChanged.connect(self.toggleEnableCenterScroll)
        self.view.verticalScrollBar().rangeChanged.connect(self.toggleEnableCenterScroll)
        self.centerButton.setEnabled(False)

        # - color picker
        self.colorSamplerButton = QToolButton()
        if IS_KRITA:
            self.colorSamplerButton.setIcon(Krita.instance().icon("krita_tool_color_sampler"))
        else:
            self.colorSamplerButton.setText("C")
        self.colorSamplerButton.setToolTip("Sample color from image")
        self.colorSamplerButton.setCheckable(True)
        self.colorSamplerButton.setChecked(False)
        self.colorSamplerButton.toggled.connect(self.toggleSampleColor)
        self.colorSamplerButton.setEnabled(False)

        # add to layout
        self.view.setCornerWidget(self.centerButton)
        layout.addWidget(self.view)
        self.view.setVisible(True)
        #
        toolLayout = QHBoxLayout()
        toolLayout.setContentsMargins(0, 0, 0, 0) # don't add more space around the widget
        toolLayout.addWidget(self.zoomSpinBox, stretch=1)
        toolLayout.addWidget(self.fitButton)
        toolLayout.addWidget(self.hMirrorButton)
        toolLayout.addWidget(self.vMirrorButton)
        toolLayout.addWidget(self.rotateSelector.widget() if useAngleSelector else self.rotateSpinBox, stretch=0)
        toolLayout.addWidget(self.colorSamplerButton)
        self.toolbar = QWidget(self)
        self.toolbar.setLayout(toolLayout)
        self.toolbar.hide()

        self.toggleButtonsEnabled(False)

    def setToolbarVis(self, vis: bool):
        # The shared toolbar is owned by ReferenceTabsWidget.
        self.toolbar.hide()

    def zoomBy(self, deltaX: int, deltaY: int):
        currentZoom: int = self.zoomSpinBox.value()
        viewSize: QSize = self.view.maximumViewportSize()
        zoomX: float = 100 * deltaX / viewSize.width()
        zoomY: float = 100 * deltaY / viewSize.height()
        # Inverted: Mouse up/left zooms in, down/right zooms out
        self.setZoom(currentZoom - int(zoomX + zoomY))
    def panBy(self, deltaX: int, deltaY: int):
        hBar: QScrollBar = self.view.horizontalScrollBar()
        vBar: QScrollBar = self.view.verticalScrollBar()
        viewSize: QSize = self.view.maximumViewportSize()
        # Inverted: Mouse up/left moves scrollbar to the bottom/right
        hBar.setValue(hBar.value() - int(deltaX / viewSize.width() * hBar.maximum()))
        vBar.setValue(vBar.value() - int(deltaY / viewSize.height() * vBar.maximum()))
    def dragPanBy(self, deltaX: int, deltaY: int):
        hBar: QScrollBar = self.view.horizontalScrollBar()
        vBar: QScrollBar = self.view.verticalScrollBar()
        hBar.setValue(hBar.value() - deltaX)
        vBar.setValue(vBar.value() - deltaY)
    def rotateBy(self, deltaX: int, deltaY: int):
        currentRotation: float = self.rotation()
        # From 90 to 270, increasing = left instead of right
        if 90 <= currentRotation < 270:
            deltaX *= -1
        # From 180 to 360, increasing = up instead of down
        if 180 <= currentRotation < 360:
            deltaY *= -1
        self.setRotation(currentRotation + deltaX + deltaY)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Space:
            if event.modifiers() == Qt.KeyboardModifier.NoModifier:
                self.panMode = True
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
                self.zoomMode = True
            elif event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
                self.rotateMode = True

        return QWidget.keyPressEvent(self, event)

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Space:
            self.zoomMode = False
            self.panMode = False
            self.rotateMode = False
            self.prevMousePos = None

        return QWidget.keyReleaseEvent(self, event)

    def mousePressEvent(self, event: QMouseEvent):
        if (event.button() == Qt.MouseButton.LeftButton
                and not self.isSamplingColor
                and not self.imageItem.pixmap().isNull()):
            self.dragPanMode = True
            self.prevMousePos = event.pos()
            self.view.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        QWidget.mousePressEvent(self, event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.dragPanMode:
            if self.prevMousePos is not None:
                deltaMousePosX: int = event.pos().x() - self.prevMousePos.x()
                deltaMousePosY: int = event.pos().y() - self.prevMousePos.y()
                self.dragPanBy(deltaMousePosX, deltaMousePosY)
            self.prevMousePos = event.pos()
        elif self.needsMousePos():
            if self.prevMousePos is not None:
                deltaMousePosX: int = event.pos().x() - self.prevMousePos.x()
                deltaMousePosY: int = event.pos().y() - self.prevMousePos.y()
                if self.zoomMode:
                    self.zoomBy(deltaMousePosX, deltaMousePosY)
                elif self.panMode:
                    self.panBy(deltaMousePosX, deltaMousePosY)
                elif self.rotateMode:
                    self.rotateBy(deltaMousePosX, deltaMousePosY)
            self.prevMousePos = event.pos()
        elif self.isSamplingColor:
            self.selectColor(self.getColorAt(event.pos()))

    def mouseReleaseEvent(self, event: QMouseEvent):
        if (self.isSamplingColor):
            self.colorSamplerButton.setChecked(False)
            self.selectColor(self.getColorAt(event.pos()))
        if event.button() == Qt.MouseButton.LeftButton and self.dragPanMode:
            self.dragPanMode = False
            self.prevMousePos = None
            self.view.viewport().unsetCursor()

    def wheelEvent(self, event):
        # The event is delivered by this tab's view, so each tab keeps its own
        # zoom value. Positive wheel movement zooms in; negative zooms out.
        delta = event.angleDelta().y()
        if delta:
            currentZoom = self.zoomSpinBox.value()
            zoomFactor = WHEEL_ZOOM_FACTOR ** (delta / 120)
            newZoom = int(round(currentZoom * zoomFactor))
            if newZoom == currentZoom:
                newZoom += 1 if delta > 0 else -1
            self.setZoom(newZoom)
            event.accept()
        else:
            event.ignore()

    def needsMousePos(self) -> bool:
        return self.zoomMode or self.panMode or self.rotateMode

    def reloadTransforms(self, preserveFit: bool = False):
        self.view.resetTransform()
        scale: float = self.zoomSpinBox.value() / 100
        mirrorX = self.hMirrorButton.isChecked() ^ self.canvasMirrorX
        mirrorY = self.vMirrorButton.isChecked() ^ self.canvasMirrorY
        scaleX: float = scale if not mirrorX else -scale
        scaleY: float = scale if not mirrorY else -scale
        self.view.rotate(self.rotation())
        self.view.scale(scaleX, scaleY)

        if not preserveFit:
            self.setFit(False)

    def reloadTransformsAfterZoom(self, *_args):
        self.reloadTransforms()

    def reloadTransformsPreservingFit(self, *_args):
        self.reloadTransforms(preserveFit=True)

    def setCanvasMirror(self, mirrorX: bool, mirrorY: bool):
        """Apply Krita's canvas mirror state in addition to local controls."""
        mirrorX = bool(mirrorX)
        mirrorY = bool(mirrorY)
        if (mirrorX, mirrorY) == (self.canvasMirrorX, self.canvasMirrorY):
            return
        self.canvasMirrorX = mirrorX
        self.canvasMirrorY = mirrorY
        self.reloadTransforms(preserveFit=True)

    def enactFit(self):
        if self.fitButton.isChecked():
            if self.fitSetting == FitSetting.FitFullsize:
                self.setZoom(100)
            else:
                self.scaleToFit()
                # ...we flag that it is set to fit afterward
                self.setFit(True)

    def enactRotation(self):
        # Keep Fit enabled so later docker resizes continue to fit the image.
        # Avoid recalculating zoom during every drag of the angle selector.
        self.reloadTransforms(preserveFit=True)

    def setFitSetting(self, setting: int):
        self.fitSetting = setting
    def setScaleSetting(self, setting: int):
        self.scalingMode = setting
        if setting == ScaleSetting.ScaleSmooth:
            self.imageItem.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        elif setting == ScaleSetting.ScaleSharp:
            self.imageItem.setTransformationMode(Qt.TransformationMode.FastTransformation)

    def centerScrollbars(self):
        hBar: QScrollBar = self.view.horizontalScrollBar()
        vBar: QScrollBar = self.view.verticalScrollBar()
        hBar.setValue(hBar.maximum() // 2)
        vBar.setValue(vBar.maximum() // 2)

    def toggleEnableCenterScroll(self, _min: int, _max: int):
        hBar: QScrollBar = self.view.horizontalScrollBar()
        vBar: QScrollBar = self.view.verticalScrollBar()
        if hBar.maximum() == 0 and vBar.maximum() == 0:
            self.centerButton.setEnabled(False)
        else:
            self.centerButton.setEnabled(True)


    def setZoom(self, value: int):
        self.zoomSpinBox.setValue(value)

    def setFit(self, value: bool):
        self.fitButton.setChecked(value)

    def setImage(self,image=QImage()):
        self.imageItem.setPixmap(QPixmap.fromImage(image))
        self.toggleButtonsEnabled(image != QImage())

    # get the available size and scale it to fit
    def scaleToFit(self):
        if not self.imageItem.pixmap():
            return

        max_x: int = self.view.maximumViewportSize().width()
        max_y: int = self.view.maximumViewportSize().height()
        # Need to account for the rotated dimensions
        rotatedRect: QRectF = self.rotateRect()
        image_x: float = rotatedRect.width()
        image_y: float = rotatedRect.height()

        scale_x: float = max_x / image_x
        scale_y: float = max_y / image_y

        scale: float = 1.0
        if self.fitSetting == FitSetting.FitPage:
            scale = scale_x
            if scale_y < scale_x:
                scale = scale_y
        elif self.fitSetting == FitSetting.FitWidth:
            scale = scale_x
        elif self.fitSetting == FitSetting.FitHeight:
            scale = scale_y

        self.setZoom(int(scale*100))

    def resizeEvent(self, event):
        # if it should fit, resize it
        if not self.fitSetting == FitSetting.FitFullsize:
            self.enactFit()

        QWidget.resizeEvent(self, event)


    def toggleButtonsEnabled(self, value):
        self.zoomSpinBox.setEnabled(value)
        self.fitButton.setEnabled(value)
        self.hMirrorButton.setEnabled(value)
        self.vMirrorButton.setEnabled(value)
        (self.rotateSelector.widget() if useAngleSelector else self.rotateSpinBox).setEnabled(value)
        self.colorSamplerButton.setEnabled(value)

    def changeBGColor(self):
        oldColor: QColor = self.view.palette().base().color()
        colorPicker = QColorDialog(oldColor)
        colorPicker.currentColorChanged.connect(self.setBackgroundColor)
        result: int = colorPicker.exec()
        if result == QDialog.DialogCode.Rejected:
            self.setBackgroundColor(oldColor)

    def setBackgroundColor(self, color: QColor):
        palette: QPalette = self.view.palette()
        palette.setColor(QPalette.ColorRole.Base, color)
        self.view.viewport().setPalette(palette)

    def setRotation(self, angle: float):
        if useAngleSelector:
            self.rotateSelector.setAngle(angle)
        else:
            self.rotateSpinBox.setValue(int(angle))
    def rotation(self) -> float | int:
        if useAngleSelector:
            return self.rotateSelector.angle()
        else:
            return self.rotateSpinBox.value()

    def rotateRect(self) -> QRectF:
        rads: float = radians(self.rotation())
        c: float = cos(rads)
        s: float = sin(rads)
        def rotatePt(x: float, y: float) -> QPointF:
            x2: float = x * c - y * s
            y2: float = x * s + y * c
            return QPointF(x2, y2)
        # Put 0,0 as the center
        halfWidth: float = self.imageItem.pixmap().width() / 2
        halfHeight: float = self.imageItem.pixmap().height() / 2
        pts: list[QPointF] = [rotatePt(-halfWidth, -halfHeight), rotatePt(halfWidth, -halfHeight),
                              rotatePt(-halfWidth, halfHeight), rotatePt(halfWidth, halfHeight)]
        # Make a copy, not a reference...
        smallPt = QPointF(pts[0])
        largePt = QPointF(pts[0])
        for pt in pts[1:]:
            if pt.x() < smallPt.x():
                smallPt.setX(pt.x())
            if pt.y() < smallPt.y():
                smallPt.setY(pt.y())
            if pt.x() > largePt.x():
                largePt.setX(pt.x())
            if pt.y() > largePt.y():
                largePt.setY(pt.y())
        rotatedRect = QRectF(smallPt, largePt)
        # Put back to 0,0 as topleft
        # (unneeded as we are only using the width/height)
        #rotatedRect.translate(-smallPt)

        return rotatedRect

    def toggleSampleColor(self, value):
        self.isSamplingColor = bool(value)
        if self.isSamplingColor:
            cursorIconPath = os.path.join(os.path.dirname(__file__), "icons", "eye-dropper.svg")
            cursorPixmap = QIcon(cursorIconPath).pixmap(QSize(24, 24))
            if cursorPixmap.isNull():
                self.view.viewport().setCursor(QCursor(Qt.CursorShape.CrossCursor))
            else:
                self.view.viewport().setCursor(QCursor(cursorPixmap, 4, 21))
        else:
            self.view.viewport().unsetCursor()

    def getColorAt(self, pos: QPoint):
        return self.view.getColorAt(pos)

    def selectColor(self, color: QColor):
        if IS_KRITA:
            color = ManagedColor.fromQColor(color)
            Krita.instance().activeWindow().activeView().setForeGroundColor(color)
        else:
            print("Your color is:", color.name())
