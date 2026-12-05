# coding=utf-8
"""Shared plugin constants.

Keeping these values outside the OctoPrint implementation makes the small
service modules usable without importing the plugin entry point.
"""
from __future__ import absolute_import, unicode_literals


DEFAULT_TIMEOUT = 30
PLUGIN_NAME = "prusammu"
TAG_PREFIX = "prusaMMUPlugin:"
TIMEOUT_TAG = "{}timeout".format(TAG_PREFIX)
TOOL_REGEX = r"^T(\d+)"

FILAMENT_SOURCE_DEFAULT = [
  dict(name="Prusa MMU", id=PLUGIN_NAME),
]
