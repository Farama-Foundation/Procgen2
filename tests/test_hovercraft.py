import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

from .contest import ContestChecks

ENV_ID = "procgen2/Hovercraft-v0"


class TestHovercraft(ContestChecks):
    env_id = ENV_ID


@pytest.mark.parametrize(("mode", "fall_steps"), [("hard", 11), ("easy", 15)])
def test_hovercraft_gravity_and_survival(mode, fall_steps):
    with gym.make(ENV_ID, distribution_mode=mode) as env:
        env.reset(seed=42)
        for i in range(fall_steps):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([4])})
            assert reward == pytest.approx(0.005)
            assert terminated == (i == fall_steps - 1)
            assert not truncated


def test_hovercraft_thrust_and_ceiling():
    with gym.make(ENV_ID) as env:
        env.reset(seed=42)
        for i in range(7):
            _, reward, terminated, truncated, _ = env.step({"action": np.array([5])})
            assert reward == pytest.approx(0.005)
            assert terminated == (i == 6)
            assert not truncated


def test_hovercraft_collects_small_heart():
    with gym.make(ENV_ID) as env:
        env.reset(seed=31)
        # Two upward impulses every five steps balance hard-mode gravity.
        for i in range(91):
            action = (4, 4, 5, 4, 5)[i % 5]
            _, reward, terminated, truncated, _ = env.step(
                {"action": np.array([action])}
            )
            assert not terminated and not truncated
            assert reward == pytest.approx(1.005 if i == 90 else 0.005)
