"""Gymnasium registration for Hovercraft."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "hovercraft"
    _LIB_NAME = "Hovercraft"
