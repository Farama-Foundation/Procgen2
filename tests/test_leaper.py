import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

ENV_ID = "procgen2/Leaper-v0"


def test_leaper_modes():
    assert gym.spec(ENV_ID).max_episode_steps == 500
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
        fixed = env.reset(seed=7, options={"distribution_mode": "exploration"})
        np.testing.assert_equal(fixed, env.reset(seed=19))
        np.testing.assert_equal(
            fixed, env.reset(seed=1318677581, options={"distribution_mode": "hard"})
        )


def test_lane_layouts():
    with gym.make(ENV_ID) as env:
        frames = set()
        for mode in ("easy", "hard", "extreme"):
            obs, _ = env.reset(seed=42, options={"distribution_mode": mode})
            frames.add(obs["screen"].tobytes())
        assert len(frames) == 3


@pytest.mark.parametrize(("width", "height"), [(0, 64), (64, -1), (65536, 65536)])
def test_invalid_frame_size(width, height):
    with pytest.raises(RuntimeError, match="cenv_make failed"):
        gym.make(ENV_ID, width=width, height=height)
