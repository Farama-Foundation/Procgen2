"""Gymnasium registration for StarPilot."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Pilot a spaceship through waves of enemies and projectiles."""

    _GAME_DIR = "starpilot"
    _LIB_NAME = "StarPilot"
