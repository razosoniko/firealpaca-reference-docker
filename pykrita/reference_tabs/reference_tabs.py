# SPDX-FileCopyrightText: 2022 Freya Lupen <penguinflyer2222@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later


from krita import Krita, DockWidget, DockWidgetFactory, DockWidgetFactoryBase
try:
    from PyQt6.QtCore import QTimer
except ImportError:
    from PyQt5.QtCore import QTimer

from .reference_tabs_widget import ReferenceTabsWidget

DOCKER_ID = 'pykrita_reference_tabs'

# constant string for the config group in kritarc
PLUGIN_CONFIG = "plugin/ReferenceTabsDocker"


class ReferenceTabsDocker(DockWidget):

    def __init__(self):
        super().__init__()

        widget = ReferenceTabsWidget()
        self.referenceTabsWidget = widget
        self.canvasMirrorSource = None
        self.canvasMirrorY = False
        # Some Krita builds don't consistently forward mirrorChanged to the
        # Python Canvas wrapper. Polling the public state keeps the dock in
        # sync regardless of which action or shortcut changed it.
        self.mirrorSyncTimer = QTimer(self)
        self.mirrorSyncTimer.setInterval(150)
        self.mirrorSyncTimer.timeout.connect(self.syncActiveCanvasMirror)
        self.mirrorSyncTimer.start()

        # Load config from kritarc
        widget.currentFolder = Krita.instance().readSetting(PLUGIN_CONFIG, "currentFolder", "")
        widget.currentFolderChanged.connect(writeCurrentFolderToConfig)

        self.setWindowTitle("Reference Tabs")
        self.setWidget(widget)

    # This override is required.
    def canvasChanged(self, canvas):
        self.canvasMirrorY = False
        # Disconnect the previous document/view first. Krita calls this when
        # switching canvases, and the dock itself survives that switch.
        if self.canvasMirrorSource is not None:
            try:
                self.canvasMirrorSource.mirrorChanged.disconnect(self.syncCanvasMirror)
            except (RuntimeError, TypeError):
                pass
            self.canvasMirrorSource = None

        # Depending on Krita's version, canvasChanged may hand us the public
        # Canvas wrapper directly or an internal canvas. Prefer the public API.
        mirrorSource = None
        try:
            activeView = Krita.instance().activeWindow().activeView()
            mirrorSource = activeView.canvas() if activeView else None
        except (AttributeError, RuntimeError):
            pass
        if mirrorSource is None and hasattr(canvas, "mirrorChanged"):
            mirrorSource = canvas

        if mirrorSource is None or not hasattr(mirrorSource, "mirrorChanged"):
            self.referenceTabsWidget.setCanvasMirror(False, False)
            return

        self.canvasMirrorSource = mirrorSource
        try:
            mirrorSource.mirrorChanged.connect(self.syncCanvasMirror)
        except (AttributeError, RuntimeError, TypeError):
            pass
        self.syncActiveCanvasMirror()

    def syncActiveCanvasMirror(self):
        try:
            window = Krita.instance().activeWindow()
            activeView = window.activeView() if window else None
            canvas = activeView.canvas() if activeView else None
            mirrorX = bool(canvas.mirror()) if canvas else False
        except (AttributeError, RuntimeError, TypeError):
            mirrorX = False
        # Krita's public Canvas API exposes horizontal mirroring as a bool.
        # The second signal value (where available) carries the vertical state.
        self.referenceTabsWidget.setCanvasMirror(mirrorX, self.canvasMirrorY)

    def syncCanvasMirror(self, mirrorX: bool, mirrorY: bool):
        self.canvasMirrorY = bool(mirrorY)
        self.referenceTabsWidget.setCanvasMirror(mirrorX, mirrorY)

def writeCurrentFolderToConfig(currentFolder: str):
    Krita.instance().writeSetting(PLUGIN_CONFIG, "currentFolder", currentFolder)


Krita.instance().addDockWidgetFactory(DockWidgetFactory(
    DOCKER_ID, DockWidgetFactoryBase.DockPosition.DockLeft, ReferenceTabsDocker))
