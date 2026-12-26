import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

from .contest import ContestChecks

ENV_ID = "procgen2/Caterpillar-v0"


class TestCaterpillar(ContestChecks):
    env_id = ENV_ID


@pytest.mark.parametrize(
    ("mode", "seed", "finish"), [("hard", 14, 361), ("easy", 27, 390)]
)
def test_caterpillar_completion(mode, seed, finish):
    # The ship starts in a lane where sustained fire clears all twelve segments.
    with gym.make(ENV_ID, distribution_mode=mode) as env:
        env.reset(seed=seed)
        rewards = []
        for tick in range(1, finish + 1):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([9])})
            if reward:
                rewards.append(reward)
            assert terminated == (tick == finish)
            assert not truncated
        assert rewards == [1] * 11 + [13]


def test_caterpillar_fire_cooldown():
    with gym.make(ENV_ID) as env:

        def play(actions):
            obs, _ = env.reset(seed=0)
            for action in actions:
                obs, _, terminated, truncated, _ = env.step(
                    {"action": np.array([action])}
                )
                assert not terminated and not truncated
            return obs["screen"]

        np.testing.assert_array_equal(play([9] * 5), play([4] * 5))
        assert not np.array_equal(play([9] * 6), play([4] * 6))
        # After the cooldown, the first laser is still in flight.
        np.testing.assert_array_equal(play([9] * 12), play([9] * 6 + [4] * 6))


def test_caterpillar_overrun():
    with gym.make(ENV_ID, distribution_mode="easy") as env:
        env.reset(seed=4)
        for tick in range(1, 214):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([4])})
            assert reward == 0
            assert terminated == (tick == 213)
            assert not truncated
