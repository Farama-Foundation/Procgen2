"""Gymnasium registration for Ninja."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Jump between platforms and avoid hazards on the way to the goal."""

    _GAME_DIR = "ninja"
    _LIB_NAME = "Ninja"
    _EXPLORATION_SEED = 1123500215
