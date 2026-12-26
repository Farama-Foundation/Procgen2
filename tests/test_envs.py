import pickle
import tempfile
from pathlib import Path

import gymnasium as gym
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

import procgen2  # noqa: F401  # Register the environments.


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


def test_gymnasium_api(env_id):
    with gym.make(env_id) as env:
        check_env(env.unwrapped, skip_render_check=True)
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


def test_render(env_id):
    with gym.make(env_id, render_mode="single_rgb_array") as env:
        env.reset(seed=42)
        frame = env.render()
        assert isinstance(frame, np.ndarray)
        assert frame.ndim == 3 and frame.shape[2] == 3
        assert frame.dtype == np.uint8
        assert frame.any()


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
