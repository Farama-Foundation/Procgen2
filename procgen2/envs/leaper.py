"""Gymnasium registration for Leaper."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Cross the road and river to reach the far bank."""

    _GAME_DIR = "leaper"
    _LIB_NAME = "Leaper"
    _EXPLORATION_SEED = 1318677581
    _MAX_EPISODE_STEPS = 500
