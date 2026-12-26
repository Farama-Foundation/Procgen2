"""Gymnasium registration for Dodgeball."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "dodgeball"
    _LIB_NAME = "Dodgeball"
