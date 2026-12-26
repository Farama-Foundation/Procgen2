import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

from .contest import ContestChecks

ENV_ID = "procgen2/GemJourney-v0"


class TestGemJourney(ContestChecks):
    env_id = ENV_ID


@pytest.mark.parametrize(
    ("mode", "seed", "pickup", "collision"), [("hard", 1, 11, 19), ("easy", 3, 6, 13)]
)
def test_gemjourney_pickup_and_house(mode, seed, pickup, collision):
    with gym.make(ENV_ID, distribution_mode=mode) as env:
        # The rightward path crosses one gem before reaching the spawner.
        env.reset(seed=seed)
        for tick in range(1, collision + 1):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([7])})
            assert reward == (1 if tick == pickup else 0)
            assert terminated == (tick == collision)
            assert not truncated


def test_gemjourney_fire_requires_momentum_and_cooldown():
    with gym.make(ENV_ID) as env:

        def play(actions):
            obs, _ = env.reset(seed=1)
            for action in actions:
                obs, _, terminated, truncated, _ = env.step(
                    {"action": np.array([action])}
                )
                assert not terminated and not truncated
            return obs["screen"]

        np.testing.assert_array_equal(play([9] * 6), play([4] * 6))
        np.testing.assert_array_equal(play([7] * 3 + [9]), play([7] * 3 + [4]))
        assert not np.array_equal(play([7] * 4 + [9]), play([7] * 4 + [4]))
        np.testing.assert_array_equal(play([7] * 4 + [9, 9]), play([7] * 4 + [9, 4]))
