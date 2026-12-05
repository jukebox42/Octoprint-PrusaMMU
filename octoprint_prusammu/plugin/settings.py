# coding=utf-8
"""Settings defaults, validation, and cached runtime configuration."""
from __future__ import absolute_import

import octoprint.plugin

from octoprint_prusammu.common.SettingsKeys import SettingsKeys
from .constants import DEFAULT_TIMEOUT, FILAMENT_SOURCE_DEFAULT, PLUGIN_NAME


class SettingsMixin(object):
  def get_settings_defaults(self):
    return dict(
      debug=False, timeout=DEFAULT_TIMEOUT, useDefaultFilament=False,
      displayActiveFilament=True, simpleDisplayMode=False, advancedDisplayMode=True,
      defaultFilament=-1, indexAtZero=False, classicColorPicker=False,
      filamentSource=PLUGIN_NAME, filamentSources=FILAMENT_SOURCE_DEFAULT,
      filament=[dict(name="", color="", enabled=True, id=index) for index in range(1, 6)],
      filamentCount=5, filamentMap=[dict(id=index) for index in range(5)],
      useFilamentMap=False, enablePrompt=True, prusaVersion="",
    )

  def on_settings_save(self, data):
    data[SettingsKeys.TIMEOUT] = self._validated_int(
      data, SettingsKeys.TIMEOUT, DEFAULT_TIMEOUT, minimum=1)
    data[SettingsKeys.FILAMENT_COUNT] = self._validated_int(
      data, SettingsKeys.FILAMENT_COUNT, 5)

    for key in (SettingsKeys.FILAMENT, SettingsKeys.FILAMENT_MAP):
      if key not in data:
        data[key] = self._settings.get([key])
    self._resize_filament_settings(data)

    self._log("on_settings_save", data, debug=True)
    octoprint.plugin.SettingsPlugin.on_settings_save(self, data)
    self._refresh_config()

  def _validated_int(self, data, key, default, minimum=None):
    try:
      value = data[key] if key in data else self._settings.get_int([key])
      value = int(value)
      return default if minimum is not None and value < minimum else value
    except (TypeError, ValueError):
      return default

  def _resize_filament_settings(self, data):
    count = data[SettingsKeys.FILAMENT_COUNT]
    filament = data[SettingsKeys.FILAMENT]
    filament_map = data[SettingsKeys.FILAMENT_MAP]
    for index in range(len(filament), count):
      filament.append(dict(name="", color="", enabled=True, id=index + 1))
    for index in range(len(filament_map), count):
      filament_map.append(dict(id=index))
    data[SettingsKeys.FILAMENT] = filament[:count]
    data[SettingsKeys.FILAMENT_MAP] = filament_map[:count]

  def _refresh_config(self):
    boolean_keys = (SettingsKeys.DEBUG, SettingsKeys.SIMPLE_DISPLAY_MODE,
                    SettingsKeys.ADVANCED_DISPLAY_MODE, SettingsKeys.USE_DEFAULT_FILAMENT,
                    SettingsKeys.DISPLAY_ACTIVE_FILAMENT, SettingsKeys.USE_FILAMENT_MAP,
                    SettingsKeys.ENABLE_PROMPT)
    integer_keys = (SettingsKeys.TIMEOUT, SettingsKeys.DEFAULT_FILAMENT,
                    SettingsKeys.FILAMENT_COUNT)
    value_keys = (SettingsKeys.FILAMENT_SOURCE, SettingsKeys.FILAMENT_SOURCES,
                  SettingsKeys.FILAMENT_MAP, SettingsKeys.PRUSA_VERSION)
    for key in boolean_keys:
      self.config[key] = self._settings.get_boolean([key])
    for key in integer_keys:
      self.config[key] = self._settings.get_int([key])
    for key in value_keys:
      self.config[key] = self._settings.get([key])
    self._process_firmware(self.config[SettingsKeys.PRUSA_VERSION].replace("_", "."), True)
