"""Gymnasium registration for GemJourney."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Collect gems while dodging crocodiles, birds, and projectiles."""

    _GAME_DIR = "gemjourney"
    _LIB_NAME = "GemJourney"
