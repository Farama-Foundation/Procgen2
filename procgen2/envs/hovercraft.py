"""Gymnasium registration for Hovercraft."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Use thrust to stay airborne and collect hearts between obstacles."""

    _GAME_DIR = "hovercraft"
    _LIB_NAME = "Hovercraft"
