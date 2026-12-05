# coding=utf-8
"""Filament-selection prompt lifecycle."""
from __future__ import absolute_import

from threading import Timer

from octoprint_prusammu.common.Mmu import MmuKeys
from octoprint_prusammu.common.PrusaProfile import PrusaProfile
from octoprint_prusammu.common.SettingsKeys import SettingsKeys
from octoprint_prusammu.common.StateKeys import StateKeys
from .constants import TIMEOUT_TAG


class PromptMixin(object):
  """Methods that hold and release OctoPrint's job prompt."""

  def _show_prompt(self):
    self.states[StateKeys.ACTIVE] = True
    self.timer = Timer(float(self.config[SettingsKeys.TIMEOUT]), self._timeout_prompt)
    self.timer.start()
    self._plugin_manager.send_plugin_message(self._identifier, dict(action="show"))

  def _timeout_prompt(self):
    self._log("_timeout_prompt", debug=True)
    # Non-MK3 printers use their sliced tool when the prompt times out.
    if self.mmu[MmuKeys.PRUSA_VERSION] == PrusaProfile.MK3:
      if (self.config[SettingsKeys.USE_DEFAULT_FILAMENT] and
          self.config[SettingsKeys.DEFAULT_FILAMENT] > -1):
        self.states[StateKeys.SELECTED_FILAMENT] = self.config[SettingsKeys.DEFAULT_FILAMENT]
      self._printer.commands("Tx", tags={TIMEOUT_TAG})
    self._clean_up_prompt()

  def _done_prompt(self, command, tags=None):
    self._log("_done_prompt {}".format(command), debug=True)
    if str(command) == "skip":
      self._clean_up_prompt()
      self._disable_mk4_remap()
      return

    self.states[StateKeys.SELECTED_FILAMENT] = command
    if (self.mmu[MmuKeys.PRUSA_VERSION] != PrusaProfile.MK3 and
        self.mmu[MmuKeys.PRUSA_VERSION] is not None):
      self._enable_mk4_remap(command)
    self._clean_up_prompt()

  def _clean_up_prompt(self):
    self._log("_clean_up_prompt", debug=True)
    if self.timer is not None:
      self.timer.cancel()
    self.states[StateKeys.ACTIVE] = False
    self._plugin_manager.send_plugin_message(self._identifier, dict(action="close"))
    self._printer.set_job_on_hold(False)

  def _enable_mk4_remap(self, command):
    self._log("_enable_mk4_remap T{}".format(command), debug=True)
    self.filamentOverride = command

  def _disable_mk4_remap(self):
    self._log("_disable_mk4_remap", debug=True)
    self.filamentOverride = None
