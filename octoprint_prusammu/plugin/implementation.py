# coding=utf-8
"""OctoPrint entry point, composed from focused behavior modules."""
from __future__ import absolute_import, unicode_literals

from json import dumps
from flask import abort, jsonify
from flask_babel import gettext
import octoprint.plugin
from octoprint.access.permissions import Permissions, ADMIN_GROUP, USER_GROUP

from octoprint_prusammu.common.Mmu import DEFAULT_MMU_STATE
from octoprint_prusammu.common.PluginEventKeys import PluginEventKeys
from octoprint_prusammu.common.SettingsKeys import SettingsKeys
from octoprint_prusammu.common.StateKeys import DEFAULT_STATE, StateKeys
from .constants import DEFAULT_TIMEOUT, FILAMENT_SOURCE_DEFAULT, PLUGIN_NAME
from .events import EventMixin
from .prompt import PromptMixin
from .protocol import ProtocolMixin
from .settings import SettingsMixin


class PrusaMMUPlugin(PromptMixin, ProtocolMixin, EventMixin, SettingsMixin,
                     octoprint.plugin.StartupPlugin, octoprint.plugin.TemplatePlugin,
                     octoprint.plugin.AssetPlugin, octoprint.plugin.EventHandlerPlugin,
                     octoprint.plugin.SimpleApiPlugin, octoprint.plugin.SettingsPlugin):
  """Thin OctoPrint adapter; behavior belongs to the mixins above."""

  def __init__(self):
    self.filamentOverride = None
    self.timer = None
    self.states = DEFAULT_STATE.copy()
    self.mmu = DEFAULT_MMU_STATE.copy()
    self.lastMmuAction = ""
    self.config = dict(debug=False, timeout=DEFAULT_TIMEOUT, useDefaultFilament=False,
      displayActiveFilament=False, defaultFilament=-1, filamentSource=PLUGIN_NAME,
      filamentSources=[], filamentMap=[], filamentCount=5, useFilamentMap=False,
      enablePrompt=True, prusaVersion="")

  def on_after_startup(self):
    self._load_filament_sources()
    self._refresh_config()
    self.mmu = DEFAULT_MMU_STATE.copy()

  def _load_filament_sources(self):
    sources = list(FILAMENT_SOURCE_DEFAULT)
    providers = (("filamentmanager", "Filament Manager", "filamentManager"),
      ("SpoolManager", "Spool Manager", "spoolManager"), ("Spoolman", "Spool Man", "spoolMan"))
    try:
      for plugin_id, name, source_id in providers:
        plugin = self._plugin_manager.get_plugin_info(plugin_id)
        if plugin is not None and plugin.enabled:
          sources.append(dict(name=name, id=source_id))
      self._settings.set([SettingsKeys.FILAMENT_SOURCES], sources)
      self._settings.save()
    except Exception as error:
      self._log("Failed to load filament sources {}".format(error))

  def is_template_autoescaped(self):
    return True

  def get_template_configs(self):
    return [dict(type="settings", custom_bindings=False)]

  def get_assets(self):
    return dict(js=["mmuErrors.js", "mmuProgress.js", "mmuFilaments.js", "mmuNavbar.js",
      "mmuPrompt.js", "mmuSettings.js", "prusammu.js", "colorPick.js"],
      css=["prusammu.css", "colorPick.css"])

  def get_additional_permissions(self, *args, **kwargs):
    return [dict(key="SELECT", name="Select filament spool",
      description=gettext("Allows to select the filament spool"), roles=["user"], dangerous=False,
      default_groups=[ADMIN_GROUP, USER_GROUP])]

  def is_api_protected(self):
    return True

  def get_api_commands(self):
    return dict(select=["choice"], getmmu=[])

  def on_api_command(self, command, data):
    if command == "getmmu":
      return jsonify(self._fire_event(PluginEventKeys.REFRESH_NAV))
    if command != "select":
      return
    if not Permissions.PLUGIN_PRUSAMMU_SELECT.can():
      return abort(403, "Insufficient permissions")
    if not self.states[StateKeys.ACTIVE]:
      return abort(409, "No active prompt")
    choice = data["choice"]
    if choice != "skip":
      try:
        valid = 0 <= int(choice) < self.config[SettingsKeys.FILAMENT_COUNT]
      except (TypeError, ValueError):
        valid = False
      if not valid:
        return abort(400, "{} is not a valid value for filament choice".format(choice))
      self._fire_event(PluginEventKeys.MMU_CHANGE, dict(tool=choice))
    self._done_prompt(choice)

  def get_update_information(self):
    url = "https://github.com/jukebox42/Octoprint-PrusaMMU"
    return dict(PrusaMMU=dict(displayName=PLUGIN_NAME, displayVersion=self._plugin_version,
      type="github_release", user="jukebox42", repo="Octoprint-PrusaMMU",
      current=self._plugin_version, pip=url + "/releases/download/{target_version}/Octoprint-PrusaMmu.tar.gz"))

  def _log(self, msg, obj=None, debug=False):
    try:
      if not debug:
        return self._logger.info(msg)
      if not self.config.get(SettingsKeys.DEBUG):
        return
      if obj is not None:
        msg = "{} {}".format(msg, dumps(obj))
      self._logger.debug(msg)
      self._plugin_manager.send_plugin_message(self._identifier, dict(action="debug", msg=msg))
    except Exception:
      pass
