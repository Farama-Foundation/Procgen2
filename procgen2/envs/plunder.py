"""Gymnasium registration for Plunder."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Fire at enemy ships while sparing friendly ships."""

    _GAME_DIR = "plunder"
    _LIB_NAME = "Plunder"
    _MAX_EPISODE_STEPS = 4000
