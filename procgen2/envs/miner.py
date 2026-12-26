"""Gymnasium registration for Miner."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Dig for diamonds while avoiding falling rocks."""

    _GAME_DIR = "miner"
    _LIB_NAME = "Miner"
