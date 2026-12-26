"""Gymnasium registration for SafeZone."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "safezone"
    _LIB_NAME = "SafeZone"
