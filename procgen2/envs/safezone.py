"""Gymnasium registration for SafeZone."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Steer through gaps in turret fire to collect five targets."""

    _GAME_DIR = "safezone"
    _LIB_NAME = "SafeZone"
