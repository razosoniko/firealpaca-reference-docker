# SPDX-FileCopyrightText: 2022 Freya Lupen <penguinflyer2222@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later

try:
    from PyQt6.QtCore import QFileInfo, QMimeDatabase, pyqtSignal, QEvent, QLibraryInfo, QUrl, QStandardPaths, Qt
    from PyQt6.QtGui import QImage, QImageReader, QAction, QActionGroup, qGray
    from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QMenuBar, QTabWidget,
                                QFileDialog, QApplication)
    # typedefs
    #from typing import TYPE_CHECKING
    if True:#TYPE_CHECKING or IS_KRITA: # why in Krita??
        from PyQt6.QtCore import QByteArray, QMimeData
        from PyQt6.QtGui import QClipboard, QDragEnterEvent, QDropEvent, QResizeEvent
        from PyQt6.QtWidgets import QMenu
except(ImportError):
    from PyQt5.QtCore import QFileInfo, QMimeDatabase, pyqtSignal, QEvent, QLibraryInfo, QUrl, QStandardPaths, Qt
    from PyQt5.QtGui import QImage, QImageReader, qGray
    from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QMenuBar, QTabWidget,
                                QAction, QActionGroup, QFileDialog, QApplication)
    # typedefs
    #from typing import TYPE_CHECKING
    if True:#TYPE_CHECKING or IS_KRITA: # why in Krita??
        from PyQt5.QtCore import QByteArray, QMimeData
        from PyQt5.QtGui import QClipboard, QDragEnterEvent, QDropEvent, QResizeEvent
        from PyQt5.QtWidgets import QMenu

from reference_view_widget import ReferenceViewWidget, FitSetting, ScaleSetting
from plugin_settings import PluginSettings, checkSettingAction

from enum import IntEnum
import json
import os
import uuid

PLUGIN_CONFIG = "plugin/ReferenceTabsDocker" # constant string for kritarc config group

class TabsPosition(IntEnum):
    if QLibraryInfo.version().majorVersion() == 6: #PyQt6
        Top = QTabWidget.TabPosition.North.value    # 0
        Left = QTabWidget.TabPosition.West.value    # 2
        Bottom = QTabWidget.TabPosition.South.value # 1
        Right = QTabWidget.TabPosition.East.value   # 3
    else: #PyQt5
        Top = QTabWidget.TabPosition.North    # 0
        Left = QTabWidget.TabPosition.West    # 2
        Bottom = QTabWidget.TabPosition.South # 1
        Right = QTabWidget.TabPosition.East   # 3

    AutoTopOrLeft =     0b100 # 4
    AutoBottomOrLeft =  0b101 # 5
    AutoTopOrRight =    0b110 # 6
    AutoBottomOrRight = 0b111 # 7

    def isAuto(pos: int) -> bool:
        return pos & 0b100
    
    def autoLeftOrRight(pos: int) -> QTabWidget.TabPosition:
        return QTabWidget.TabPosition(TabsPosition.Right if pos & 0b10 else TabsPosition.Left)

    def autoTopOrBottom(pos: int) -> QTabWidget.TabPosition:
        return QTabWidget.TabPosition(pos & 0b01) # 0 or 1

# The main widget, containing the menu bar and tab bar.
class ReferenceTabsWidget(QWidget):

    currentFolderChanged = pyqtSignal('QString')
    currentFolder: str = ""

    def __init__(self):
        super().__init__()

        self.settings = PluginSettings(PLUGIN_CONFIG)
        self._restoringSavedTabs = False
        self._savedActiveTabIndex = 0
        self._referenceStore = self._getReferenceStorePath()
        self._referenceManifest = os.path.join(self._referenceStore, "references.json")

        self.setAcceptDrops(True)

        layout = QVBoxLayout()
        self.setLayout(layout)

        menubar = QMenuBar()

        # - File menu
        fileMenu: QMenu = menubar.addMenu("File")
        fileMenu.addAction("Open", self.openImage)
        fileMenu.addAction("Load", self.loadImage)
        fileMenu.addAction("Add Tab", self.addTab)

        fileMenu.addAction("Copy Image", self.copyImage)
        fileMenu.addAction("Paste Image", self.pasteImage)
        fileMenu.addAction("Save Image As...", self.saveImage)

        closeMenu: QMenu = fileMenu.addMenu("Close Tabs...")
        closeMenu.addAction("Close Current Tab", self.closeTab)
        closeMenu.addAction("Close All Tabs", self.closeAllTabs)
        closeMenu.addAction("Close Tabs to the Left", self.closeTabsLeft)
        closeMenu.addAction("Close Tabs to the Right", self.closeTabsRight)

        # - Image Setting menu
        settingsMenu: QMenu = menubar.addMenu("Image Settings")

        zoomSettingsMenu: QMenu = settingsMenu.addMenu("Zoom Setting")
        self.fitSettingGroup = QActionGroup(self)
        fitPageAction = QAction("Fit Page", self.fitSettingGroup)
        fitPageAction.setCheckable(True)
        fitPageAction.setData(FitSetting.FitPage)
        fitWidthAction = QAction("Fit Width", self.fitSettingGroup)
        fitWidthAction.setCheckable(True)
        fitWidthAction.setData(FitSetting.FitWidth)
        fitHeightAction = QAction("Fit Height", self.fitSettingGroup)
        fitHeightAction.setCheckable(True)
        fitHeightAction.setData(FitSetting.FitHeight)
        fitFullsizeAction = QAction("Zoom 100%", self.fitSettingGroup)
        fitFullsizeAction.setCheckable(True)
        fitFullsizeAction.setData(FitSetting.FitFullsize)

        checkSettingAction(self.settings.load("zoomSettingDefault", FitSetting.FitPage), self.fitSettingGroup)
        self.fitSettingGroup.triggered.connect(self.changeFitSetting)
        zoomSettingsMenu.addActions(self.fitSettingGroup.actions())

        scaleSettingsMenu: QMenu = settingsMenu.addMenu("Scaling Mode Setting")
        self.scaleSettingGroup = QActionGroup(self)
        scaleSmoothAction = QAction("Smooth Scaling", self.scaleSettingGroup)
        scaleSmoothAction.setCheckable(True)
        scaleSmoothAction.setData(ScaleSetting.ScaleSmooth)
        scaleFastAction = QAction("Sharp Scaling", self.scaleSettingGroup)
        scaleFastAction.setCheckable(True)
        scaleFastAction.setData(ScaleSetting.ScaleSharp)

        checkSettingAction(self.settings.load("scaleSettingDefault", ScaleSetting.ScaleSmooth), self.scaleSettingGroup)
        self.scaleSettingGroup.triggered.connect(self.changeScaleSetting)
        scaleSettingsMenu.addActions(self.scaleSettingGroup.actions())

        settingsMenu.addAction("Change Background Color...", self.changeBGColor)


        # - UI Setting menu
        settingsMenu2: QMenu = menubar.addMenu("UI Settings")

        self.toggleToolbarAction: QAction = settingsMenu2.addAction("Show Toolbar")
        self.toggleToolbarAction.setCheckable(True)
        self.toggleToolbarAction.triggered.connect(self.setToolbarVis)
        self.toggleToolbarAction.setChecked(self.settings.load("showToolbar", True))

        tabPosSettingsMenu: QMenu = settingsMenu2.addMenu("Tabs Position")
        self.tabPosSettingGroup = QActionGroup(self)
        tabPosAutoTLAction = QAction("Auto Top or Left", self.tabPosSettingGroup)
        tabPosAutoTLAction.setCheckable(True)
        tabPosAutoTLAction.setData(TabsPosition.AutoTopOrLeft)
        tabPosAutoBLAction = QAction("Auto Bottom or Left", self.tabPosSettingGroup)
        tabPosAutoBLAction.setCheckable(True)
        tabPosAutoBLAction.setData(TabsPosition.AutoBottomOrLeft)
        tabPosAutoTRAction = QAction("Auto Top or Right", self.tabPosSettingGroup)
        tabPosAutoTRAction.setCheckable(True)
        tabPosAutoTRAction.setData(TabsPosition.AutoTopOrRight)
        tabPosAutoBRAction = QAction("Auto Bottom or Right", self.tabPosSettingGroup)
        tabPosAutoBRAction.setCheckable(True)
        tabPosAutoBRAction.setData(TabsPosition.AutoBottomOrRight)
        tabPosTopAction = QAction("Top", self.tabPosSettingGroup)
        tabPosTopAction.setCheckable(True)
        tabPosTopAction.setData(TabsPosition.Top)
        tabPosLeftAction = QAction("Left", self.tabPosSettingGroup)
        tabPosLeftAction.setCheckable(True)
        tabPosLeftAction.setData(TabsPosition.Left)
        tabPosBottomAction = QAction("Bottom", self.tabPosSettingGroup)
        tabPosBottomAction.setCheckable(True)
        tabPosBottomAction.setData(TabsPosition.Bottom)
        tabPosRightAction = QAction("Right", self.tabPosSettingGroup)
        tabPosRightAction.setCheckable(True)
        tabPosRightAction.setData(TabsPosition.Right)
        tabPosAutoTLAction.setChecked(True)
        self.tabsPosition: int = self.settings.load("tabsPosition", TabsPosition.AutoTopOrLeft)
        checkSettingAction(self.tabsPosition, self.tabPosSettingGroup)
        self.tabPosSettingGroup.triggered.connect(self.changeTabsPosition)
        tabPosSettingsMenu.addActions(self.tabPosSettingGroup.actions())

        tabsAutoHideAction: QAction = settingsMenu2.addAction("Hide Tabs When Solo", self.toggleAutoHideTabs)
        tabsAutoHideAction.setCheckable(True)
        tabsAutoHideAction.setChecked(self.settings.load("tabsHideSolo", True))


        layout.setMenuBar(menubar)
        # Don't overwrite Krita's application menubar on macOS.
        menubar.setNativeMenuBar(False)

        # Tab bar
        self.tabWidget = QTabWidget(self)
        self.tabWidget.setTabsClosable(True)
        self.tabWidget.tabBar().installEventFilter(self)
        self.tabWidget.tabCloseRequested.connect(self.closeRequestedTab)
        self.tabWidget.setMovable(True)
        self.tabWidget.setDocumentMode(True)
        self.tabWidget.currentChanged.connect(self.checkCorrectFitSetting)
        self.tabWidget.currentChanged.connect(self.checkCorrectScaleSetting)
        self.tabWidget.currentChanged.connect(self._saveTabs)
        self.tabWidget.setTabBarAutoHide(tabsAutoHideAction.isChecked())

        self.changeIcons()

        layout.addWidget(self.tabWidget)

        self.filter: str = generateFiletypeFilter()
        self.restoreSavedTabs()

    def _getReferenceStorePath(self) -> str:
        try:
            appDataLocation = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppDataLocation)
        except AttributeError:
            appDataLocation = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        path = os.path.join(appDataLocation, "reference-tabs")
        os.makedirs(path, exist_ok=True)
        return path

    def _readSavedTabs(self) -> list:
        try:
            with open(self._referenceManifest, "r", encoding="utf-8") as manifest:
                savedState = json.load(manifest)
            if isinstance(savedState, dict):
                self._savedActiveTabIndex = savedState.get("current", 0)
                tabs = savedState.get("tabs", [])
            else:
                tabs = savedState
            return tabs if isinstance(tabs, list) else []
        except (OSError, ValueError, TypeError):
            return []

    def _saveTabs(self):
        if self._restoringSavedTabs:
            return
        tabs = []
        for tabIdx in range(self.tabWidget.count()):
            tab = self.tabWidget.widget(tabIdx)
            tabs.append({
                "image": getattr(tab, "_savedImageName", None),
                "source": getattr(tab, "_sourcePath", ""),
                "label": self.tabWidget.tabText(tabIdx),
            })
        temporaryManifest = self._referenceManifest + ".tmp"
        try:
            savedState = {
                "current": self.tabWidget.currentIndex(),
                "tabs": tabs,
            }
            with open(temporaryManifest, "w", encoding="utf-8") as manifest:
                json.dump(savedState, manifest, ensure_ascii=False, indent=2)
            os.replace(temporaryManifest, self._referenceManifest)
        except OSError:
            try:
                os.remove(temporaryManifest)
            except OSError:
                pass

    def _storeTabImage(self, tab, image: QImage):
        oldImageName = getattr(tab, "_savedImageName", None)
        imageName = uuid.uuid4().hex + ".png"
        imagePath = os.path.join(self._referenceStore, imageName)
        if not image.save(imagePath, "PNG"):
            return
        tab._savedImageName = imageName
        if oldImageName and oldImageName != imageName:
            try:
                os.remove(os.path.join(self._referenceStore, oldImageName))
            except OSError:
                pass

    def restoreSavedTabs(self):
        savedTabs = self._readSavedTabs()
        self._restoringSavedTabs = True
        try:
            for savedTab in savedTabs:
                self.addTab()
                tabIdx = self.tabWidget.count() - 1
                tab = self.tabWidget.widget(tabIdx)
                imageName = savedTab.get("image")
                imagePath = os.path.join(self._referenceStore, imageName) if imageName else ""
                if imageName and os.path.isfile(imagePath):
                    reader = QImageReader(imagePath)
                    reader.setAutoTransform(True)
                    image = reader.read()
                    if not image.isNull():
                        tab.setImage(image)
                        tab._savedImageName = imageName
                        tab.setFit(True)
                sourcePath = savedTab.get("source", "")
                label = savedTab.get("label", "Empty")
                tab._sourcePath = sourcePath
                self.tabWidget.setTabText(tabIdx, label)
                self.tabWidget.setTabToolTip(tabIdx, sourcePath)
        finally:
            self._restoringSavedTabs = False
        if self.tabWidget.count():
            activeTabIndex = max(0, min(self._savedActiveTabIndex, self.tabWidget.count() - 1))
            self.tabWidget.setCurrentIndex(activeTabIndex)
        self._saveTabs()

    def changeEvent(self, event: QEvent):
        if event.type() == QEvent.Type.PaletteChange:
            self.changeIcons()

    def eventFilter(self, watched, event):
        if (watched is self.tabWidget.tabBar()
                and event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.MiddleButton):
            tabIdx = watched.tabAt(event.pos())
            if tabIdx >= 0:
                self.closeRequestedTab(tabIdx)
                event.accept()
                return True
        return QWidget.eventFilter(self, watched, event)

    def setCanvasMirror(self, mirrorX: bool, mirrorY: bool):
        # Keep every reference tab in step, including tabs that are not active.
        for tabIdx in range(self.tabWidget.count()):
            tab = self.tabWidget.widget(tabIdx)
            if isinstance(tab, ReferenceViewWidget):
                tab.setCanvasMirror(mirrorX, mirrorY)

    def changeIcons(self):
        # If Krita, use Krita's plain close-tab icon
        # instead of Fusion's stylized X on Qt5, or red close button on Qt6.
        try:
            Krita.instance().icon("close-tab")
            iconName = "close-tab.svg"
            if qGray(self.palette().window().color().rgb()) > 127:
                # light theme: dark icons
                iconName = "dark_" + iconName
            else:
                # dark theme: light icons
                iconName = "light_" + iconName
            self.tabWidget.setStyleSheet(
                """
                QTabBar::close-button {
                    image: url(:/%s);
                    padding: 2px;
                    padding-top: 3px;
                }
                QTabBar::close-button:hover {
                    border-width: 1px;
                    border-style: ridge;
                }
                QTabBar::close-button:pressed {
                    border-width: 1px;
                    border-style: inset;
                }
                """ % iconName
            )
        except:
            pass

    def resizeEvent(self, event: QResizeEvent):
        if TabsPosition.isAuto(self.tabsPosition):
            self.autoTabsPosition(event.oldSize())

        QWidget.resizeEvent(self, event)


    # Menu functions
    def openImage(self, filePath: (str | None) = None):
        self.addTab()
        self.tabWidget.setCurrentIndex(self.tabWidget.count()-1)
        self.loadImage(filePath)

    def loadImage(self, filePath: (str | None) = None):
        # Make sure there's a tab open first
        if self.tabWidget.count() == 0:
            self.addTab()

        # Attempt to load supported formats,
        # then return nothing if it's not valid
        if filePath is None:
            filePath, _filter = QFileDialog.getOpenFileName(None, "Open an image", filter=self.filter, directory=self.currentFolder)
            self.setCurrentFolder(QFileDialog().directoryUrl().toLocalFile())
            if filePath is None:
                return
        reader = QImageReader(filePath)
        # Automatically use rotation metadata (typically found in photographs)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            return

        self.loadImageData(image, filePath)

    def loadImageData(self, image: QImage, filePath: str):
        tabIdx: int = self.tabWidget.currentIndex()
        tab: QWidget = self.tabWidget.widget(tabIdx)
        tab.setImage(image)
        tab.setFit(True)
        tab._sourcePath = filePath
        self._storeTabImage(tab, image)
        self.setTabLabels(tabIdx, filePath)
        self._saveTabs()

    def setTabLabels(self, tabIdx, filePath):
        # Label the tab with the filename (sans path),
        # and tooltip with full path
        self.tabWidget.setTabText(tabIdx, QFileInfo(filePath).fileName())
        self.tabWidget.setTabToolTip(tabIdx, filePath)
        tab = self.tabWidget.widget(tabIdx)
        if tab:
            tab._sourcePath = filePath
        self._saveTabs()

    def setCurrentFolder(self, folder):
        self.currentFolder = folder
        self.currentFolderChanged.emit(self.currentFolder)

    def addTab(self):
        tab = ReferenceViewWidget(self.tabWidget)
        tab._savedImageName = None
        tab._sourcePath = ""
        self.tabWidget.addTab(tab, "Empty")
        for action in self.fitSettingGroup.actions():
            if action.isChecked():
                tab.setFitSetting(action.data())
        for action in self.scaleSettingGroup.actions():
            if action.isChecked():
                tab.setScaleSetting(action.data())
        tab.setToolbarVis(self.toggleToolbarAction.isChecked())
        self._saveTabs()

    def closeTab(self):
        idx: int = self.tabWidget.currentIndex()
        self.closeRequestedTab(idx)

    def closeRequestedTab(self, idx):
        tab: QWidget = self.tabWidget.widget(idx)
        if tab:
            imageName = getattr(tab, "_savedImageName", None)
            self.tabWidget.removeTab(idx)
            tab.close()
            if imageName:
                try:
                    os.remove(os.path.join(self._referenceStore, imageName))
                except OSError:
                    pass
            self._saveTabs()

    def closeAllTabs(self):
       while True:
            idx: int = self.tabWidget.currentIndex()
            if idx == -1:
                return
            self.closeRequestedTab(idx)

    def closeTabsLeft(self):
       while True:
            idxLeft: int = self.tabWidget.currentIndex() - 1
            if not self.tabWidget.widget(idxLeft):
                return
            self.closeRequestedTab(idxLeft)

    def closeTabsRight(self):
       while True:
            idxRight: int = self.tabWidget.currentIndex() + 1
            if not self.tabWidget.widget(idxRight):
                return
            self.closeRequestedTab(idxRight)

    def changeBGColor(self):
        tab: QWidget = self.tabWidget.currentWidget()
        if tab.__class__ is ReferenceViewWidget:
            tab.changeBGColor()

    def setToolbarVis(self, vis: bool):
        self.settings.save("showToolbar", vis)
        for tabIdx in range(0, self.tabWidget.count()):
            tab: QWidget = self.tabWidget.widget(tabIdx)
            if tab:
                tab.setToolbarVis(vis)

    def changeTabsPosition(self, action: QAction):
        self.tabsPosition = action.data()

        if TabsPosition.isAuto(self.tabsPosition):
            self.autoTabsPosition()
        else:
            self.tabWidget.setTabPosition(QTabWidget.TabPosition(self.tabsPosition))

        self.settings.save("tabsPosition", int(self.tabsPosition))

    def autoTabsPosition(self, oldWidgetSize=None):
        isHorizontal = self.size().width() > self.size().height()
        wasHorizontal = oldWidgetSize.width() > oldWidgetSize.height() if oldWidgetSize else None
        shouldReposition = oldWidgetSize == None or isHorizontal != wasHorizontal
        if shouldReposition:
            if isHorizontal: # use vertical tabs
                self.tabWidget.setTabPosition(TabsPosition.autoLeftOrRight(self.tabsPosition))
            else: # vertical or square; use horizontal tabs
                self.tabWidget.setTabPosition(TabsPosition.autoTopOrBottom(self.tabsPosition))

    def toggleAutoHideTabs(self):
        self.tabWidget.setTabBarAutoHide(not self.tabWidget.tabBarAutoHide())
        self.settings.save("tabsHideSolo", self.tabWidget.tabBarAutoHide())


    # Drag and drop support
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls() or event.mimeData().hasImage():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        self.pasteImage(event.mimeData())

    def pasteImage(self, mimedata: (QMimeData | None) = None):
        if mimedata is None:
            mimedata = QApplication.instance().clipboard().mimeData()

        foundImage: bool = False

        if mimedata.hasUrls():
            filePaths = mimedata.urls()
            # for now, always open in new tab
            for path in filePaths:
                # toLocalFile removes "file:///" on Windows
                # and "file://" on other OSes
                localPath = path.toLocalFile()
                if localPath != "":
                    foundImage = True
                    self.openImage(localPath)
        if not foundImage and mimedata.hasImage():
            filePath = "Pasted Image"
            if mimedata.hasUrls():
                filePath = mimedata.urls()[0].toString()
            image = mimedata.imageData()
            if not image.isNull():
                foundImage = True
                self.addTab()
                self.tabWidget.setCurrentIndex(self.tabWidget.count()-1)
                self.loadImageData(image, filePath)

        #if not foundImage:
        #    print("paste failed")

    def copyImage(self):
        tab: QWidget = self.tabWidget.currentWidget()
        if not tab.__class__ is ReferenceViewWidget:
            return
        image: QImage = tab.imageItem.pixmap().toImage()
        if image.isNull():
            return
        clipboard: QClipboard = QApplication.instance().clipboard()
        clipboard.setImage(image)
        filePath: str = self.tabWidget.tabToolTip(self.tabWidget.currentIndex())
        # fromUserInput puts the "file://" back
        filePath: QUrl = QUrl().fromUserInput(filePath)
        if not filePath.isEmpty(): # if it's not "Pasted Image"
            clipboard.mimeData().setUrls([filePath])

    def saveImage(self):
        tab: QWidget = self.tabWidget.currentWidget()
        if not tab.__class__ is ReferenceViewWidget:
            return
        image: QImage = tab.imageItem.pixmap().toImage()
        if image.isNull():
            return

        filePath, _filter = QFileDialog.getSaveFileName(None, "Save image as", filter=self.filter, directory=self.currentFolder)
        self.setCurrentFolder(QFileDialog().directoryUrl().toLocalFile())
        if not filePath:
            return

        image.save(filePath)

        self.setTabLabels(self.tabWidget.currentIndex(), filePath)

    def changeFitSetting(self, action: QAction):
        tab: QWidget = self.tabWidget.currentWidget()
        if tab.__class__ is ReferenceViewWidget:
            tab.setFitSetting(action.data())

    def checkCorrectFitSetting(self):
        tab: QWidget = self.tabWidget.currentWidget()
        if not tab.__class__ is ReferenceViewWidget:
            return
        for action in self.fitSettingGroup.actions():
            if action.data() == tab.fitSetting:
                action.setChecked(True)

    def changeScaleSetting(self, action):
        tab: QWidget = self.tabWidget.currentWidget()
        if tab.__class__ is ReferenceViewWidget:
            tab.setScaleSetting(action.data())

    def checkCorrectScaleSetting(self):
        tab: QWidget = self.tabWidget.currentWidget()
        if not tab.__class__ is ReferenceViewWidget:
            return
        for action in self.scaleSettingGroup.actions():
            if action.data() == tab.scalingMode:
                action.setChecked(True)

# Generate the formats filter for the file dialog.
def generateFiletypeFilter() -> str:
    # Ask QImage what files it can load.
    # With Krita, this will return more formats than standard Qt.
    imgFormats: list[QByteArray] = QImageReader.supportedImageFormats()

    formatList: list[str] = []
    filterList: list[str] = []
    db: QMimeDatabase = QMimeDatabase()

    for formatBytes in imgFormats:
        # convert QByteArray to string and prepend "*."
        formatList.append(f"*.{str(formatBytes, 'utf-8')}")

    for format in formatList:
        formatDesc = db.mimeTypeForFile(format).comment()
        # Some formats (camera raw) don't have proper entries, so hide those.
        # They're still listed in "All supported formats".
        if formatDesc != "unknown":
            # "Krita document (*.kra)", etc
            filterList.append(f"{formatDesc} ({format})")

    formatAllString: str = " ".join(formatList)
    # Alphabetical by description,
    # then "All supported formats (*.bmp *.kra *.png ...)" first.
    filterList.sort()
    filterList.insert(0, f"All supported formats ({formatAllString})")

    return ";;".join(filterList)
