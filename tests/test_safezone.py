import gymnasium as gym
import numpy as np

import procgen2  # noqa: F401

from .contest import ContestChecks

ENV_ID = "procgen2/SafeZone-v0"


class TestSafeZone(ContestChecks):
    env_id = ENV_ID


def test_safezone_wave_and_fire():
    with gym.make(ENV_ID) as env:
        initial, _ = env.reset(seed=1)
        for tick in range(1, 44):
            obs, reward, terminated, truncated, _ = env.step({"action": np.array([4])})
            if tick < 10:
                np.testing.assert_equal(obs, initial)
            if tick == 10:
                assert not np.array_equal(obs["screen"], initial["screen"])
            assert reward == 0
            assert not truncated
            # The first volley starts at step 40. This seed starts in its path.
            assert terminated == (tick == 43)


def test_safezone_rotation_and_thrust():
    with gym.make(ENV_ID) as env:

        def play(action):
            env.reset(seed=6)
            return env.step({"action": np.array([action])})[0]["screen"]

        assert not np.array_equal(play(1), play(7))
        assert not np.array_equal(play(3), play(5))
        np.testing.assert_array_equal(play(9), play(4))


def test_safezone_collect_goal():
    with gym.make(ENV_ID) as env:
        env.reset(seed=6)
        for tick in range(1, 27):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([5])})
            assert reward == (1 if tick == 26 else 0)
            assert not terminated and not truncated
