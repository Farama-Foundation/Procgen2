"""Gymnasium registration for Caterpillar."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Defend the bottom rows by shooting descending caterpillar segments."""

    _GAME_DIR = "caterpillar"
    _LIB_NAME = "Caterpillar"
