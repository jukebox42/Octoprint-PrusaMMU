# coding=utf-8
"""Event bus and navbar integration."""
from __future__ import absolute_import

from octoprint.events import Events

from octoprint_prusammu.common.Mmu import DEFAULT_MMU_STATE, MmuKeys, MmuStates
from octoprint_prusammu.common.PluginEventKeys import PluginEventKeys
from octoprint_prusammu.common.PrusaProfile import PrusaProfile
from octoprint_prusammu.common.SettingsKeys import SettingsKeys


class EventMixin(object):
  def _update_navbar(self):
    self._plugin_manager.send_plugin_message(self._identifier, dict(
      action="nav", tool=self.mmu[MmuKeys.TOOL], previousTool=self.mmu[MmuKeys.PREV_TOOL],
      state=self.mmu[MmuKeys.STATE], response=self.mmu[MmuKeys.RESPONSE],
      responseData=self.mmu[MmuKeys.RESPONSE_DATA],
      prusaVersion=self.mmu[MmuKeys.PRUSA_VERSION]))

  def _fire_event(self, key, payload=None):
    if key != PluginEventKeys.MMU_CHANGE:
      self._event_bus.fire(key, payload=payload)
    next_state = self.mmu.copy()
    if payload is not None:
      next_state.update(payload)
    comparable = (MmuKeys.STATE, MmuKeys.TOOL, MmuKeys.PREV_TOOL, MmuKeys.RESPONSE,
                  MmuKeys.RESPONSE_DATA, MmuKeys.PRUSA_VERSION)
    if all(self.mmu[key] == next_state[key] for key in comparable):
      return next_state
    self.mmu = next_state
    self._event_bus.fire(key, payload=next_state)
    return next_state

  @staticmethod
  def register_custom_events(*args, **kwargs):
    return [PluginEventKeys.REGISTER_MMU_CHANGE, PluginEventKeys.REGISTER_MMU_CHANGED,
            PluginEventKeys.REGISTER_REFRESH_NAV, PluginEventKeys.REGISTER_SHOW_PROMPT]

  def on_event(self, event, payload=None):
    if event == PluginEventKeys.MMU_CHANGE:
      self._fire_event(PluginEventKeys.MMU_CHANGED, self.mmu)
      self._update_navbar()
    elif event == PluginEventKeys.REFRESH_NAV:
      self._update_navbar()
    elif event == PluginEventKeys.SHOW_PROMPT:
      self._show_prompt()
    elif event == Events.PRINT_STARTED:
      self._on_print_started()
    elif event == Events.DISCONNECTED:
      self._disable_mk4_remap()
      self._fire_event(PluginEventKeys.MMU_CHANGE, DEFAULT_MMU_STATE.copy())
    elif (event in (Events.PRINT_DONE, Events.PRINT_CANCELLED) or
          (event == Events.PRINT_FAILED and self.mmu[MmuKeys.STATE] != MmuStates.ATTENTION)):
      state = DEFAULT_MMU_STATE.copy()
      state[MmuKeys.STATE] = MmuStates.OK
      state[MmuKeys.PRUSA_VERSION] = self.mmu[MmuKeys.PRUSA_VERSION]
      self._disable_mk4_remap()
      self._fire_event(PluginEventKeys.MMU_CHANGE, state)

  def _on_print_started(self):
    if self.mmu[MmuKeys.PRUSA_VERSION] is None:
      self.mmu[MmuKeys.PRUSA_VERSION] = PrusaProfile.MK3
    if (self.mmu[MmuKeys.PRUSA_VERSION] != PrusaProfile.MK3 and
        self.config[SettingsKeys.ENABLE_PROMPT]):
      self._show_prompt()
      if not self._printer.set_job_on_hold(True):
        self._log("PAUSE FAILED?", debug=True)
