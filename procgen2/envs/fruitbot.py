"""Gymnasium registration for FruitBot."""

from procgen2 import _ModeEnv


class Env(_ModeEnv):
    """Collect fruit and avoid non-fruit objects along the course."""

    _GAME_DIR = "fruitbot"
    _LIB_NAME = "FruitBot"
