"""Gymnasium registration for StarPilot."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "starpilot"
    _LIB_NAME = "StarPilot"
