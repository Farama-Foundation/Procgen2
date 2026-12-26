"""Gymnasium registration for GemJourney."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "gemjourney"
    _LIB_NAME = "GemJourney"
