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
from importlib.metadata import PackageNotFoundError, version
from typing import TYPE_CHECKING, Any

import gymnasium as gym
import numpy as np
from farama_notifications import notifications
from gymnasium.utils.ezpickle import EzPickle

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

    def __init__(
        self, render_mode: str | None = None, seed: int | None = None, **options: Any
    ) -> None:
        # EzPickle stores these exact args so __reduce__ can reconstruct us.
        EzPickle.__init__(self, render_mode=render_mode, seed=seed, **options)

        self._env = _make_env(
            self._GAME_DIR, self._LIB_NAME, render_mode, seed, options
        )
        self.observation_space = self._env.observation_space
        self.action_space = self._env.action_space
        self.render_mode = render_mode

    # ------------------------------------------------------------------
    # Gymnasium interface
    # ------------------------------------------------------------------

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
        """Start a new level, optionally reseeding the game."""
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


# ---------------------------------------------------------------------------
# Per-game concrete classes
# ---------------------------------------------------------------------------


class _CoinRunEnv(_ProcGen2Env):
    """
    CoinRun — classic platformer. Reach the coin, avoid hazards.

    Observation space : Dict{ "screen": Box(0, 255, (12288,), uint8) }  (64×64×3 flat)
    Action space      : Dict{ "action": MultiDiscrete([15]) }
    """

    _GAME_DIR = "coinrun"
    _LIB_NAME = "CoinRun"


class _ClimberEnv(_ProcGen2Env):
    """
    Climber — collect all stars on a vertical platformer map.

    Observation space : Dict{ "screen": Box(0, 255, (12288,), uint8) }  (64×64×3 flat)
    Action space      : Dict{ "action": MultiDiscrete([15]) }
    """

    _GAME_DIR = "climber"
    _LIB_NAME = "Climber"


class _BossFightEnv(_ProcGen2Env):
    _GAME_DIR = "bossfight"
    _LIB_NAME = "BossFight"


class _CaveFlyerEnv(_ProcGen2Env):
    _GAME_DIR = "caveflyer"
    _LIB_NAME = "CaveFlyer"


class _ChaserEnv(_ProcGen2Env):
    _GAME_DIR = "chaser"
    _LIB_NAME = "Chaser"


class _JumperEnv(_ProcGen2Env):
    _GAME_DIR = "jumper"
    _LIB_NAME = "Jumper"


class _MazeEnv(_ProcGen2Env):
    _GAME_DIR = "maze"
    _LIB_NAME = "Maze"


for env_class in (
    _BossFightEnv,
    _CaveFlyerEnv,
    _ChaserEnv,
    _ClimberEnv,
    _CoinRunEnv,
    _JumperEnv,
    _MazeEnv,
):
    gym.register(
        id=f"procgen2/{env_class._LIB_NAME}-v0",
        entry_point=f"procgen2:{env_class.__name__}",
        max_episode_steps=1000,
    )
