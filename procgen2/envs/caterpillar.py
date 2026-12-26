"""Gymnasium registration for Caterpillar."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "caterpillar"
    _LIB_NAME = "Caterpillar"
