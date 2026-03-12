"""Fenêtres OBSpilot."""

from obspilot.windows.actions import ActionsWindow
from obspilot.windows.connection import ConnectionWindow
from obspilot.windows.scenes import CreateSceneWindow, ScenesWindow
from obspilot.windows.sources import CreateSourceWindow, SourcesWindow

__all__ = [
    "ConnectionWindow",
    "CreateSceneWindow",
    "ScenesWindow",
    "CreateSourceWindow",
    "SourcesWindow",
    "ActionsWindow",
]
