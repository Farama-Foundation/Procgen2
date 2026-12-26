"""Gymnasium registration for Heist."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Use matching keys to unlock doors and reach the gem."""

    _GAME_DIR = "heist"
    _LIB_NAME = "Heist"
    _EXPLORATION_SEED = 876640971
