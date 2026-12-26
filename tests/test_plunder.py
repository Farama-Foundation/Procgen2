import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

ENV_ID = "procgen2/Plunder-v0"


def test_plunder_modes():
    assert gym.spec(ENV_ID).max_episode_steps == 4000
    with gym.make(ENV_ID, distribution_mode="EASY") as env:
        easy, _ = env.reset(seed=42)
        for mode in ("hard", "extreme", "memory", 0):
            obs, _ = env.reset(seed=42, options={"distribution_mode": mode})
            assert env.observation_space.contains(obs)
            transition = env.step({"action": np.array([7])})
            assert env.observation_space.contains(transition[0])
            assert np.isfinite(float(transition[1]))
            np.testing.assert_equal(env.reset(seed=42)[0], obs)
            if mode == 0:
                np.testing.assert_equal(easy, obs)
            elif mode == "hard":
                assert not np.array_equal(easy["screen"], obs["screen"])
        with pytest.raises(ValueError, match="does not support exploration"):
            env.reset(options={"distribution_mode": "exploration"})


def test_cannon_cooldown():
    with gym.make(ENV_ID) as env:

        def play(*actions):
            obs, _ = env.reset(seed=42)
            for action in actions:
                obs, _, terminated, truncated, _ = env.step(
                    {"action": np.array([action])}
                )
                assert not terminated and not truncated
            return obs["screen"]

        np.testing.assert_array_equal(play(9, 9), play(4, 4))
        assert not np.array_equal(play(9, 9, 9, 9), play(4, 4, 4, 4))


@pytest.mark.parametrize(("width", "height"), [(0, 64), (64, -1), (65536, 65536)])
def test_invalid_frame_size(width, height):
    with pytest.raises(RuntimeError, match="cenv_make failed"):
        gym.make(ENV_ID, width=width, height=height)
