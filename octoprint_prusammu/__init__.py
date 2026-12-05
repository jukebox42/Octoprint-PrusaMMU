# coding=utf-8
"""OctoPrint plugin entry point.

The implementation is kept in :mod:`octoprint_prusammu.plugin`; this module
only exposes the metadata and hook registry OctoPrint discovers at startup.
"""
from __future__ import absolute_import

from octoprint_prusammu.plugin.implementation import PrusaMMUPlugin


__plugin_name__ = "Prusa MMU"
__plugin_pythoncompat__ = ">=3,<4"
__plugin_implementation__ = PrusaMMUPlugin()
__plugin_hooks__ = {
  "octoprint.access.permissions": __plugin_implementation__.get_additional_permissions,
  "octoprint.comm.protocol.gcode.queuing": __plugin_implementation__.gcode_queuing_hook,
  "octoprint.comm.protocol.gcode.received": __plugin_implementation__.gcode_received_hook,
  "octoprint.comm.protocol.gcode.sent": __plugin_implementation__.gcode_sent_hook,
  "octoprint.comm.protocol.firmware.info": __plugin_implementation__.firmware_info_hook,
  "octoprint.events.register_custom_events": __plugin_implementation__.register_custom_events,
  "octoprint.plugin.softwareupdate.check_config": __plugin_implementation__.get_update_information,
}
