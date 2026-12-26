import pickle
import subprocess
import sys
import tempfile
from contextlib import closing
from functools import partial
from pathlib import Path

import gymnasium as gym
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

import procgen2
from cenv import CEnv


@pytest.fixture(
    params=[
        "procgen2/BossFight-v0",
        "procgen2/CaveFlyer-v0",
        "procgen2/Chaser-v0",
        "procgen2/Climber-v0",
        "procgen2/CoinRun-v0",
        "procgen2/Jumper-v0",
        "procgen2/Maze-v0",
        *sorted(
            key
            for key, spec in gym.registry.items()
            if isinstance(spec.entry_point, str)
            and spec.entry_point.startswith("procgen2.envs.")
        ),
    ]
)
def env_id(request):
    return request.param


def test_gymnasium_api(env_id, monkeypatch):
    monkeypatch.setenv("SDL_VIDEO_DRIVER", "dummy")
    with gym.make(env_id) as env:
        check_env(env.unwrapped)
        obs, _ = env.reset(seed=42)
        assert env.observation_space.contains(obs)
        assert obs["screen"].shape == (64 * 64 * 3,)
        assert obs["screen"].dtype == np.uint8
        assert obs["screen"].any()
        initial_screen = obs["screen"].copy()
        obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
        assert env.observation_space.contains(obs)
        assert np.isfinite(float(reward))
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
        assert isinstance(info, dict)
        obs, _ = env.reset(seed=42)
        np.testing.assert_array_equal(obs["screen"], initial_screen)


@pytest.mark.parametrize("mode", ["rgb_array", "single_rgb_array"])
def test_render(env_id, mode):
    with gym.make(env_id, render_mode=mode, width=127, height=95) as env:
        assert env.render_mode == mode
        assert mode in env.metadata["render_modes"]
        assert env.metadata["render_fps"] == 15
        obs, _ = env.reset(seed=42)
        assert obs["screen"].shape == (64 * 64 * 3,)
        frame = env.render()
        assert isinstance(frame, np.ndarray)
        assert frame.shape == (95, 127, 3)
        assert frame.dtype == np.uint8
        assert frame.any()
        original = frame.copy()
        env.step({"action": np.array([7])})
        next_frame = env.render()
        assert isinstance(next_frame, np.ndarray)
        assert not np.shares_memory(frame, next_frame)
        np.testing.assert_array_equal(frame, original)


def test_human_render(env_id, monkeypatch):
    """Showing the game must not change the trajectory or depend on another instance."""
    monkeypatch.setenv("SDL_VIDEO_DRIVER", "dummy")
    with gym.make(env_id) as reference, gym.make(env_id, render_mode="human") as viewer:
        assert "human" in viewer.metadata["render_modes"]
        np.testing.assert_equal(reference.reset(seed=42), viewer.reset(seed=42))
        assert viewer.render() is None
        action = {"action": np.array([7])}
        np.testing.assert_equal(reference.step(action), viewer.step(action))
        reference.close()
        viewer.reset(seed=43)
        assert viewer.render() is None


def test_headless_game_survives_window_close(monkeypatch):
    """Closing the final SDL window must leave earlier software renderers alive."""
    monkeypatch.setenv("SDL_VIDEO_DRIVER", "dummy")
    with gym.make("procgen2/Hovercraft-v0", render_mode="rgb_array") as env:
        env.reset(seed=42)
        before = env.render()
        assert isinstance(before, np.ndarray)
        with gym.make("procgen2/Maze-v0", render_mode="human") as viewer:
            viewer.reset(seed=42)
        env.step({"action": np.array([5])})
        after = env.render()
        assert isinstance(after, np.ndarray)
        assert not np.array_equal(after, before)
        env.reset(seed=42)
        restored = env.render()
        assert isinstance(restored, np.ndarray)
        np.testing.assert_array_equal(restored, before)


def test_render_without_mode():
    with gym.make("procgen2/CoinRun-v0") as env:
        env.reset(seed=42)
        with pytest.raises(gym.error.Error, match="render_mode"):
            env.render()


def test_headless_render_without_video_driver(monkeypatch):
    # SDL caches environment variables on first use, even across games.
    monkeypatch.setenv("SDL_VIDEO_DRIVER", "no-such-driver")
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import gymnasium as gym
import procgen2
import pytest

with gym.make("procgen2/Maze-v0", render_mode="rgb_array") as env:
    env.reset(seed=42)
    assert env.render().any()
    with pytest.raises(RuntimeError, match="cenv_make failed"):
        gym.make("procgen2/Maze-v0", render_mode="human")
""",
        ],
        check=True,
    )


def test_vector_env(env_id):
    env = gym.make_vec(env_id, num_envs=2, vectorization_mode="sync")
    try:
        obs, _ = env.reset(seed=0)
        assert env.observation_space.contains(obs)
        assert not np.array_equal(*obs["screen"])
        obs, rewards, terminated, truncated, _ = env.step(env.action_space.sample())
        assert env.observation_space.contains(obs)
        assert rewards.shape == terminated.shape == truncated.shape == (2,)
    finally:
        env.close()


def test_closed_environment():
    game = gym.make("procgen2/CoinRun-v0", render_mode="single_rgb_array").unwrapped
    game.close()
    game.close()  # Closing twice must be safe.
    with pytest.raises(gym.error.ClosedEnvironmentError):
        game.reset()
    with pytest.raises(gym.error.ClosedEnvironmentError):
        game.step(game.action_space.sample())
    with pytest.raises(gym.error.ClosedEnvironmentError):
        game.render()


def test_reconstructed_environment(env_id):
    """Replay a seeded trajectory in an independent copy of the game."""
    with gym.make(env_id, render_mode="single_rgb_array") as env:
        game = env.unwrapped
        with pickle.loads(pickle.dumps(game)) as copy:
            assert copy.render_mode == game.render_mode
            np.testing.assert_equal(game.reset(seed=49), copy.reset(seed=49))
            game.action_space.seed(29)
            for _ in range(10):
                action = game.action_space.sample()
                transition = game.step(action)
                np.testing.assert_equal(transition, copy.step(action))
                if transition[2] or transition[3]:
                    break


def test_cenv_pickle(tmp_path, monkeypatch):
    """Reopen the original library after the private copy has been deleted."""
    monkeypatch.chdir(procgen2._ROOT)
    library = Path(procgen2._lib_path("coinrun", "CoinRun")).relative_to(procgen2._ROOT)
    options = {"width": 127, "height": 95}
    with closing(CEnv(str(library), "rgb_array", options, asset_root=".")) as game:
        expected = game.reset(seed=42)
        game.step(7)
        options.clear()
        data = pickle.dumps(game)

    monkeypatch.chdir(tmp_path)
    with pickle.loads(data) as restored:
        np.testing.assert_equal(restored.reset(seed=42), expected)
        assert restored.render().shape == (95, 127, 3)


def test_cenv_spawn_vector():
    """Each spawned worker reconstructs a separate game from the same pickle."""
    with closing(gym.make("procgen2/CoinRun-v0")) as env:
        assert isinstance(env.unwrapped, procgen2._ProcGen2Env)
        data = pickle.dumps(env.unwrapped._env)

    vector = gym.vector.AsyncVectorEnv(
        [partial(pickle.loads, data)] * 2, context="spawn"
    )
    try:
        obs, _ = vector.reset(seed=42)
        assert vector.observation_space.contains(obs)
        assert not np.array_equal(*obs["screen"])
        obs, *_ = vector.step(vector.action_space.sample())
        assert vector.observation_space.contains(obs)
    finally:
        vector.close()


def test_assets_outside_checkout(tmp_path, monkeypatch):
    """A game must find its own textures without changing the caller's directory."""
    monkeypatch.chdir(tmp_path)
    with gym.make("procgen2/CoinRun-v0") as env:
        obs, _ = env.reset(seed=42)
        assert obs["screen"].any()
        assert Path.cwd() == tmp_path


def test_private_library_cleanup(tmp_path, monkeypatch):
    """Closing an environment must release its private library, even on Windows."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    with gym.make("procgen2/CoinRun-v0") as env:
        env.reset(seed=42)
        assert any(tmp_path.iterdir())
    assert not any(tmp_path.iterdir())
