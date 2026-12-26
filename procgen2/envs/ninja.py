"""Gymnasium registration for Ninja."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "ninja"
    _LIB_NAME = "Ninja"
    _EXPLORATION_SEED = 1123500215
