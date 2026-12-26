"""Gymnasium registration for Miner."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "miner"
    _LIB_NAME = "Miner"
