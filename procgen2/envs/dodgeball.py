"""Gymnasium registration for Dodgeball."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Dodge incoming balls and knock out opponents before reaching the exit."""

    _GAME_DIR = "dodgeball"
    _LIB_NAME = "Dodgeball"
