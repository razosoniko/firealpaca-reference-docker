# SPDX-FileCopyrightText: 2024 Freya Lupen <penguinflyer2222@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later


try:
    from krita import Krita
except:
    Krita = False
    try:
        from PyQt6.QtCore import QSettings
    except:
        from PyQt5.QtCore import QSettings
    import os.path

import sys
if sys.version_info.major == 3 and sys.version_info.minor < 11:
    from enum import IntEnum

# Class to handle saving/loading settings to kritarc if running from Krita
# or a settings.ini in the plugin folder if not
class PluginSettings():

    def __init__(self, configString):
        self.PLUGIN_CONFIG = configString

        if not Krita:
            self.settings = QSettings(os.path.join(os.path.dirname(__file__), "settings.ini"), QSettings.Format.IniFormat)

    def load(self, settingName, defaultValue):
        if Krita:
            if sys.version_info.major == 3 and sys.version_info.minor < 11:
                # Can't convert str(IntEnum) to int on Python <3.11
                if isinstance(defaultValue, IntEnum):
                    defaultValue = int(defaultValue)

            value = Krita.instance().readSetting(self.PLUGIN_CONFIG, settingName, str(defaultValue))
        else:
            value = self.settings.value(settingName, defaultValue)

        if isinstance(defaultValue, str):
            return value
        elif defaultValue.__class__ is bool:
            # Krita "True", QSettings "true"
            if value.__class__ is str:
                value = value.lower() == "true"
            return value
        elif isinstance(defaultValue, int): # check after bool, bool is a subclass of int 
            return int(value)
        elif isinstance(defaultValue, float):
            return float(value)
        else:
            # print(f"Warning: unhandled loadSetting type {defaultValue.__class__}, this may cause errors")
            return defaultValue

    def save(self, settingName, settingValue):
        if Krita:
            Krita.instance().writeSetting(self.PLUGIN_CONFIG, settingName, str(settingValue))
        else:
            self.settings.setValue(settingName, settingValue)

# convenience function
def checkSettingAction(settingValue, actionGroup):
    for action in actionGroup.actions():
        if action.data() == settingValue:
            action.setChecked(True)
