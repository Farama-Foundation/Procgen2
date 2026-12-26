"""Gymnasium registration for FruitBot."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    _GAME_DIR = "fruitbot"
    _LIB_NAME = "FruitBot"
