"""
Procgen2 — Gymnasium-compatible environments.

Registration happens automatically on import:

    import gymnasium as gym
    import procgen2

    env = gym.make("procgen2/CoinRun-v0")
    env = gym.make("procgen2/Climber-v0")
"""

import os
import sys
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
from pkgutil import iter_modules
from typing import TYPE_CHECKING, Any

import gymnasium as gym
import numpy as np
from farama_notifications import notifications
from gymnasium.utils.ezpickle import EzPickle

from . import envs

if TYPE_CHECKING:
    from cenv import CEnv

try:
    __version__ = version("procgen2")
except PackageNotFoundError:
    # A source checkout can be imported before the editable install.
    __version__ = "unknown"

if message := notifications.get("procgen2", {}).get(__version__):
    print(message, file=sys.stderr)

# Installed wheels keep both lib/ and assets/ inside the package. Editable
# installs use per-game build directories and the checkout's assets/ instead.
_HERE = os.path.dirname(os.path.abspath(__file__))
_PACKAGED = os.path.isdir(os.path.join(_HERE, "lib"))
_ROOT = _HERE if _PACKAGED else os.path.dirname(_HERE)


def _lib_path(game_dir: str, lib_name: str) -> str:
    """Return the platform-appropriate shared library path."""
    if sys.platform == "darwin":
        ext = "dylib"
    elif sys.platform == "win32":
        ext = "dll"
    else:
        ext = "so"

    filename = f"lib{lib_name}.{ext}"
    if _PACKAGED:
        return os.path.join(_ROOT, "lib", filename)
    return os.path.join(_ROOT, "games", game_dir, "build", filename)


def _make_env(
    game_dir: str,
    lib_name: str,
    render_mode: str | None,
    seed: int | None,
    options: dict[str, Any],
) -> "CEnv":
    """Shared factory: load library, build CEnv, raise readable error if missing."""
    from cenv.cenv import CEnv

    lib = _lib_path(game_dir, lib_name)
    if not os.path.isdir(os.path.join(_ROOT, "assets")):
        raise FileNotFoundError(f"Missing Procgen2 assets directory under {_ROOT}")
    if not os.path.isfile(lib):
        if _PACKAGED:
            raise FileNotFoundError(
                f"Missing native library {lib}. Reinstall the Procgen2 wheel."
            )
        raise FileNotFoundError(
            f"{lib_name} shared library not found at:\n  {lib}\n"
            f"Build it with:\n"
            f"  cmake -S games/{game_dir} -B games/{game_dir}/build -DCMAKE_BUILD_TYPE=Release\n"
            f"  cmake --build games/{game_dir}/build --parallel"
        )

    init_options = dict(options)
    if seed is not None:
        init_options["seed"] = seed

    return CEnv(
        lib, render_mode=render_mode, options=init_options or None, asset_root=_ROOT
    )


# ---------------------------------------------------------------------------
# Base mixin — shared Gymnasium boilerplate for every game wrapper
# ---------------------------------------------------------------------------


class _ProcGen2Env(gym.Env, EzPickle):
    """
    Thin gymnasium.Env + EzPickle wrapper around a CEnv shared-library instance.

    EzPickle makes the environment picklable so it can be used with
    multiprocessing-based vector environments (AsyncVectorEnv) without any
    additional serialisation logic.
    """

    metadata = {"render_modes": ["human", "single_rgb_array"], "render_fps": 15}

    _GAME_DIR: str
    _LIB_NAME: str
    _MAX_EPISODE_STEPS = 1000

    def __init__(
        self, render_mode: str | None = None, seed: int | None = None, **options: Any
    ) -> None:
        # EzPickle stores these exact args so __reduce__ can reconstruct us.
        EzPickle.__init__(self, render_mode=render_mode, seed=seed, **options)

        seed, options = self._prepare_options(seed, options.copy())
        self._env = _make_env(
            self._GAME_DIR, self._LIB_NAME, render_mode, seed, options
        )
        self.observation_space = self._env.observation_space
        self.action_space = self._env.action_space
        self.render_mode = render_mode

    def _prepare_options(
        self, seed: int | None, options: dict[str, Any]
    ) -> tuple[int | None, dict[str, Any]]:
        return seed, options

    # ------------------------------------------------------------------
    # Gymnasium interface
    # ------------------------------------------------------------------

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
        """Start a new level, optionally reseeding the game."""
        seed, options = self._prepare_options(seed, dict(options or {}))
        super().reset(seed=seed)  # sets self._np_random (required by check_env)
        return self._env.reset(seed=seed, options=options)

    def step(
        self, action: int | np.integer | np.ndarray | dict[str, np.ndarray]
    ) -> tuple[dict[str, np.ndarray], float, bool, bool, dict[str, Any]]:
        """Apply an action and return the Gymnasium transition."""
        return self._env.step(action)

    def render(self) -> np.ndarray:
        """Return the current RGB frame."""
        return self._env.render()

    def close(self) -> None:
        """Release the native game instance."""
        self._env.close()


DISTRIBUTION_MODE = {
    "easy": 0,
    "hard": 1,
    "extreme": 2,
    "memory": 10,
    "exploration": 20,
}


class _ModeEnv(_ProcGen2Env):
    """Select a distribution at construction or change it for subsequent resets."""

    _DEFAULT_MODE = "hard"
    _EXPLORATION_SEED: int | None = None
    _distribution_mode: int | None = None

    def _prepare_options(
        self, seed: int | None, options: dict[str, Any]
    ) -> tuple[int | None, dict[str, Any]]:
        requested = options.get(
            "distribution_mode",
            self._DEFAULT_MODE
            if self._distribution_mode is None
            else self._distribution_mode,
        )
        mode = (
            DISTRIBUTION_MODE.get(requested.lower())
            if isinstance(requested, str)
            else requested
        )
        if (
            isinstance(mode, bool)
            or not isinstance(mode, int)
            or mode not in DISTRIBUTION_MODE.values()
        ):
            raise ValueError(f"{requested!r} is not a valid distribution mode")
        native_mode = mode
        if mode == DISTRIBUTION_MODE["exploration"]:
            if self._EXPLORATION_SEED is None:
                raise ValueError(f"{self._LIB_NAME} does not support exploration mode")
            native_mode = DISTRIBUTION_MODE["hard"]
            seed = self._EXPLORATION_SEED
            options.pop("seed", None)
        self._distribution_mode = mode
        options["distribution_mode"] = native_mode
        return seed, options


# ---------------------------------------------------------------------------
# Per-game concrete classes
# ---------------------------------------------------------------------------


class _CoinRunEnv(_ModeEnv):
    """
    CoinRun — classic platformer. Reach the coin, avoid hazards.

    Observation space : Dict{ "screen": Box(0, 255, (12288,), uint8) }  (64×64×3 flat)
    Action space      : Dict{ "action": MultiDiscrete([15]) }
    """

    _GAME_DIR = "coinrun"
    _LIB_NAME = "CoinRun"
    _EXPLORATION_SEED = 1949448038


class _ClimberEnv(_ModeEnv):
    """
    Climber — collect all stars on a vertical platformer map.

    Observation space : Dict{ "screen": Box(0, 255, (12288,), uint8) }  (64×64×3 flat)
    Action space      : Dict{ "action": MultiDiscrete([15]) }
    """

    _GAME_DIR = "climber"
    _LIB_NAME = "Climber"
    _EXPLORATION_SEED = 1561126160


class _BossFightEnv(_ModeEnv):
    _GAME_DIR = "bossfight"
    _LIB_NAME = "BossFight"


class _CaveFlyerEnv(_ModeEnv):
    _GAME_DIR = "caveflyer"
    _LIB_NAME = "CaveFlyer"
    _EXPLORATION_SEED = 1259048185


class _ChaserEnv(_ModeEnv):
    _GAME_DIR = "chaser"
    _LIB_NAME = "Chaser"
    _DEFAULT_MODE = "easy"  # Preserve Chaser-v0's original level distribution.


class _JumperEnv(_ModeEnv):
    _GAME_DIR = "jumper"
    _LIB_NAME = "Jumper"
    _MAX_EPISODE_STEPS = 2000  # Memory mode allows longer episodes.
    _EXPLORATION_SEED = 1434825276


class _MazeEnv(_ModeEnv):
    _GAME_DIR = "maze"
    _LIB_NAME = "Maze"
    _EXPLORATION_SEED = 158988835


for env_class in (
    _BossFightEnv,
    _CaveFlyerEnv,
    _ChaserEnv,
    _ClimberEnv,
    _CoinRunEnv,
    _JumperEnv,
    _MazeEnv,
    # Each module in procgen2.envs provides a wrapper for one native game.
    *(
        import_module(module.name).Env
        for module in iter_modules(envs.__path__, prefix=f"{envs.__name__}.")
    ),
):
    gym.register(
        id=f"procgen2/{env_class._LIB_NAME}-v0",
        entry_point=f"{env_class.__module__}:{env_class.__name__}",
        max_episode_steps=env_class._MAX_EPISODE_STEPS,
    )
