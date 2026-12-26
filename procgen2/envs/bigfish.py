"""Gymnasium registration for BigFish."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Eat smaller fish to grow while avoiding larger fish."""

    _GAME_DIR = "bigfish"
    _LIB_NAME = "BigFish"
    _MAX_EPISODE_STEPS = 6000
