import gymnasium as gym
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

import procgen2  # noqa: F401  # Register the environments.


@pytest.fixture(params=["procgen2/CoinRun-v0", "procgen2/Climber-v0"])
def env_id(request):
    return request.param


def test_gymnasium_api(env_id):
    with gym.make(env_id) as env:
        check_env(env.unwrapped, skip_render_check=True)
        obs, _ = env.reset(seed=42)
        assert env.observation_space.contains(obs)
        assert obs["screen"].shape == (64 * 64 * 3,)
        assert obs["screen"].dtype == np.uint8
        obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
        assert env.observation_space.contains(obs)
        assert np.isfinite(reward)
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
        assert isinstance(info, dict)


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
