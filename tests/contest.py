"""Shared contract for each of the contest ports."""

import gymnasium as gym
import numpy as np
import pytest

from .native_lifecycle import check_native_lifecycle


class ContestChecks:
    env_id: str

    def test_native_lifecycle(self):
        check_native_lifecycle(self.env_id, action=7)

    def test_modes(self):
        assert gym.spec(self.env_id).max_episode_steps == 1000
        with gym.make(self.env_id, distribution_mode="EASY") as env:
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
                else:
                    assert not np.array_equal(easy["screen"], obs["screen"])
            with pytest.raises(ValueError, match="does not support exploration"):
                env.reset(options={"distribution_mode": "exploration"})

    @pytest.mark.parametrize(("width", "height"), [(0, 64), (64, -1), (65536, 65536)])
    def test_invalid_frame_size(self, width, height):
        with pytest.raises(RuntimeError, match="cenv_make failed"):
            gym.make(self.env_id, width=width, height=height)
