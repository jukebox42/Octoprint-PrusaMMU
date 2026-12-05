# coding=utf-8
"""Prusa firmware detection and G-code protocol handlers."""
from __future__ import absolute_import

from re import search

from octoprint_prusammu.common.Mmu import (MmuStates, MmuKeys, MMU3Codes,
  MMU3RequestCodes, MMU3ResponseCodes, MMU3MK4Commands)
from octoprint_prusammu.common.PluginEventKeys import PluginEventKeys
from octoprint_prusammu.common.PrusaProfile import PrusaProfile, detect_connection_profile
from octoprint_prusammu.common.SettingsKeys import SettingsKeys
from octoprint_prusammu.common.StateKeys import StateKeys
from .constants import TIMEOUT_TAG, TOOL_REGEX


class ProtocolMixin(object):
  """Translate printer output into the plugin's stable MMU state model."""

  def firmware_info_hook(self, comm_instance, firmware_name, firmware_data, *args, **kwargs):
    self._process_firmware(firmware_data["MACHINE_TYPE"])

  def _process_firmware(self, machine_type, force=False):
    version = self.mmu[MmuKeys.PRUSA_VERSION]
    if version == "" or version is None or force:
      if machine_type == "" and force:
        self._printer.commands("M115")
        self.mmu[MmuKeys.PRUSA_VERSION] = None
        return
      version = detect_connection_profile(machine_type)
      self._log("_process_firmware: {}".format(version), obj=machine_type, debug=True)
    if version != PrusaProfile.MK3:
      self._fire_event(PluginEventKeys.MMU_CHANGE, dict(state=MmuStates.OK, prusaVersion=version))
    else:
      self._fire_event(PluginEventKeys.MMU_CHANGE, dict(prusaVersion=version))

  def gcode_queuing_hook(self, comm, phase, cmd, cmd_type, gcode,
                         subcode=None, tags=None, *args, **kwargs):
    tags = tags or set()
    if TIMEOUT_TAG in tags:
      return
    if self.filamentOverride is not None and search(TOOL_REGEX, cmd):
      return [("T{}".format(self.filamentOverride),)]
    if (self.filamentOverride is None and self.config[SettingsKeys.USE_FILAMENT_MAP]
        and search(TOOL_REGEX, cmd)):
      try:
        tool = int(search(TOOL_REGEX, cmd).group(1))
        return [("T{}".format(int(self.config[SettingsKeys.FILAMENT_MAP][tool]["id"])),)]
      except (IndexError, KeyError, TypeError, ValueError) as error:
        self._log("Unable to remap {}: {}".format(cmd, error), debug=True)
        return
    if (self.mmu[MmuKeys.PRUSA_VERSION] not in (PrusaProfile.MK3, None) or
        cmd.startswith("M1600")):
      return
    if cmd.startswith("M109 S"):
      return self._handle_temperature_command(cmd)
    if self.config[SettingsKeys.ENABLE_PROMPT] and cmd.startswith("Tx"):
      if self._printer.set_job_on_hold(True):
        self._fire_event(PluginEventKeys.SHOW_PROMPT)
      return None,

  def _handle_temperature_command(self, cmd):
    selected = self.states[StateKeys.SELECTED_FILAMENT]
    if selected is None:
      return
    self._fire_event(PluginEventKeys.MMU_CHANGE, dict(tool=selected))
    self.states[StateKeys.SELECTED_FILAMENT] = None
    return [(cmd,), ("T{}".format(selected),)]

  def gcode_received_hook(self, comm, line, *args, **kwargs):
    if self.mmu[MmuKeys.PRUSA_VERSION] is None and line.startswith("FIRMWARE_NAME"):
      self._process_firmware(line)
    if self.mmu[MmuKeys.PRUSA_VERSION] is None:
      return line
    if self.mmu[MmuKeys.PRUSA_VERSION] == PrusaProfile.MK3:
      self.mk3_gcode_received(line)
    else:
      self.mk4_gcode_received(line)
    return line

  def gcode_sent_hook(self, comm, phase, cmd, cmd_type, gcode,
                      subcode=None, tags=None, *args, **kwargs):
    match = search(TOOL_REGEX, cmd)
    if not match:
      return
    tool = match.group(1)
    if self.mmu[MmuKeys.TOOL] != tool:
      self.mmu[MmuKeys.PREV_TOOL] = self.mmu[MmuKeys.TOOL]
    self.mmu[MmuKeys.TOOL] = tool

  def mk4_gcode_received(self, line):
    if "MMU2:" in line:
      if self.mmu[MmuKeys.LAST_LINE] == line:
        return
      self.mmu[MmuKeys.LAST_LINE] = line
    if MMU3MK4Commands.PAUSED_USER in line:
      if self.mmu[MmuKeys.STATE] not in (MmuStates.PAUSED_USER, MmuStates.ATTENTION):
        self._mk4_event(MmuStates.PAUSED_USER, MMU3ResponseCodes.ERROR, "c")
      self.lastMmuAction = MmuStates.PAUSED_USER
      return
    errors = ((MMU3MK4Commands.ERROR, "c"), (MMU3MK4Commands.ERROR_FILAMENT, "f"),
              (MMU3MK4Commands.ERROR_INTERNAL, "d"), (MMU3MK4Commands.ERROR_TMC, "e"))
    for command, data in errors:
      if command in line:
        self._mk4_event(MmuStates.ATTENTION, MMU3ResponseCodes.ERROR, data)
        return
    loading = ((MMU3MK4Commands.LOADING_FINDA, "5"),
               (MMU3MK4Commands.LOADING_EXTRUDER, "6"),
               (MMU3MK4Commands.LOADING_FSENSOR, "7"))
    for command, data in loading:
      if command in line:
        self._mk4_event(MmuStates.LOADING, MMU3ResponseCodes.PROCESSING, data,
                        tool=self.mmu[MmuKeys.TOOL])
        self.lastMmuAction = MmuStates.LOADING
        return
    if MMU3MK4Commands.UNLOADING_FINAL in line:
      self._mk4_event(MmuStates.UNLOADING, MMU3ResponseCodes.PROCESSING, "3")
      self.lastMmuAction = MmuStates.UNLOADING_FINAL
    elif MMU3MK4Commands.UNLOADING in line:
      self._mk4_event(MmuStates.UNLOADING, MMU3ResponseCodes.PROCESSING, "3")
      self.lastMmuAction = MmuStates.UNLOADING
    elif MMU3MK4Commands.ACTION_DONE in line:
      if self.lastMmuAction == MmuStates.LOADING:
        self._mk4_event(MmuStates.LOADED, MMU3ResponseCodes.FINISHED, "2",
                        previousTool="", tool=self.mmu[MmuKeys.TOOL])
        self.lastMmuAction = MmuStates.LOADED
      elif self.lastMmuAction == MmuStates.UNLOADING_FINAL:
        self._mk4_event(MmuStates.OK, MMU3ResponseCodes.FINISHED, "2")
        self.lastMmuAction = MmuStates.OK
    elif search(MMU3MK4Commands.START_MATCH, line):
      self._mk4_event(MmuStates.STARTING, MMU3ResponseCodes.FINISHED, "0")
      self._mk4_event(MmuStates.OK, MMU3ResponseCodes.FINISHED, "0")
      self.lastMmuAction = MmuStates.OK

  def _mk4_event(self, state, response, response_data, **payload):
    payload.update(state=state, response=response, responseData=response_data)
    self._fire_event(PluginEventKeys.MMU_CHANGE, payload)

  def mk3_gcode_received(self, line):
    if search(MMU3Codes.GENERAL_MATCH, line):
      if self.mmu[MmuKeys.LAST_LINE] == line:
        return
      self.mmu[MmuKeys.LAST_LINE] = line
      match = search(MMU3Codes.GROUP_MATCH, line)
      if match is None:
        return
      request, tool, response, response_data = match.groups()
      if self.mmu[MmuKeys.STATE] == MmuStates.ATTENTION and response == MMU3ResponseCodes.ERROR:
        self._fire_event(PluginEventKeys.MMU_CHANGE, dict(
          state=MmuStates.ATTENTION, response=response, responseData=response_data))
        return
      actions = {
        MMU3RequestCodes.TOOL: (MmuStates.LOADING, MmuStates.LOADED, True),
        MMU3RequestCodes.LOAD: (MmuStates.LOADING_MMU, MmuStates.OK, True),
        MMU3RequestCodes.UNLOAD: (MmuStates.UNLOADING, MmuStates.OK, False),
        MMU3RequestCodes.CUT: (MmuStates.CUTTING, MmuStates.OK, True),
        MMU3RequestCodes.EJECT: (MmuStates.EJECTING, MmuStates.OK, True),
      }
      if request == MMU3RequestCodes.RESET:
        self._mk3_event(MmuStates.OK, response, response_data)
      elif request in actions:
        active, complete, include_tool = actions[request]
        state = complete if response == MMU3ResponseCodes.FINISHED else active
        extra = dict(tool=tool) if include_tool and state == active else {}
        if request == MMU3RequestCodes.TOOL and state == MmuStates.LOADED:
          extra["previousTool"] = ""
        self._mk3_event(state, response, response_data, **extra)
      return
    if ((MMU3Codes.SAVING_PARKING in line or MMU3Codes.COOLDOWN_PENDING in line) and
        self.mmu[MmuKeys.STATE] != MmuStates.ATTENTION):
      self._fire_event(PluginEventKeys.MMU_CHANGE, dict(state=MmuStates.ATTENTION))
    elif self.mmu[MmuKeys.STATE] == MmuStates.PAUSED_USER and MMU3Codes.LCD_CHANGED in line:
      self.mmu[MmuKeys.LAST_LINE] = ""

  def _mk3_event(self, state, response, response_data, **payload):
    payload.update(state=state, response=response, responseData=response_data)
    self._fire_event(PluginEventKeys.MMU_CHANGE, payload)
