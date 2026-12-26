"""Distribution selection for the seven original Gymnasium environments."""

import gymnasium as gym
import numpy as np
import pytest

import procgen2  # noqa: F401

GAMES = ("BossFight", "CaveFlyer", "Chaser", "Climber", "CoinRun", "Jumper", "Maze")
EXPLORATION = {
    "CoinRun": 1949448038,
    "CaveFlyer": 1259048185,
    "Jumper": 1434825276,
    "Maze": 158988835,
    "Climber": 1561126160,
}


@pytest.mark.parametrize("game", GAMES)
def test_modes_and_original_default(game):
    with gym.make(f"procgen2/{game}-v0") as env:
        original, _ = env.reset(seed=42)
        screens = {}
        for mode, code in (("easy", 0), ("hard", 1), ("extreme", 2), ("memory", 10)):
            options = {"distribution_mode": mode}
            obs, _ = env.reset(seed=42, options=options)
            assert options == {"distribution_mode": mode}
            assert env.observation_space.contains(obs)
            screens[mode] = obs["screen"].copy()
            obs, reward, _, _, _ = env.step({"action": np.array([4])})
            assert env.observation_space.contains(obs)
            assert np.isfinite(float(reward))
            numeric, _ = env.reset(seed=42, options={"distribution_mode": code})
            np.testing.assert_array_equal(numeric["screen"], screens[mode])
            np.testing.assert_equal(env.reset(seed=42)[0], numeric)
        default = "easy" if game == "Chaser" else "hard"
        np.testing.assert_array_equal(original["screen"], screens[default])
        if game != "BossFight":
            assert not np.array_equal(screens["easy"], screens["hard"])
        if game in ("Jumper", "Maze", "CaveFlyer"):
            assert not np.array_equal(screens["memory"], screens["hard"])
        if game == "Chaser":
            assert not np.array_equal(screens["extreme"], screens["hard"])


def test_bossfight_bullet_speed():
    # Difficulty changes projectile motion, not the initial frame.
    with (
        gym.make("procgen2/BossFight-v0", distribution_mode="easy") as easy,
        gym.make("procgen2/BossFight-v0", distribution_mode="hard") as hard,
    ):
        easy.reset(seed=42)
        hard.reset(seed=42)
        for _ in range(100):
            a = easy.step({"action": np.array([4])})
            b = hard.step({"action": np.array([4])})
            if not np.array_equal(a[0]["screen"], b[0]["screen"]):
                return
            if any(a[2:4]) or any(b[2:4]):
                break
        pytest.fail("BossFight difficulties produced identical trajectories")


@pytest.mark.parametrize("game", GAMES)
def test_exploration(game):
    env_id = f"procgen2/{game}-v0"
    if game not in EXPLORATION:
        with pytest.raises(ValueError, match="does not support exploration"):
            gym.make(env_id, distribution_mode="exploration")
        return
    with gym.make(env_id, distribution_mode="exploration") as env:
        first = env.reset(seed=17)
        np.testing.assert_equal(first, env.reset(seed=29))
        reference = env.reset(
            seed=EXPLORATION[game], options={"distribution_mode": "hard"}
        )
        np.testing.assert_equal(reference, first)
        np.testing.assert_equal(reference, env.reset(options={"distribution_mode": 20}))


@pytest.mark.parametrize("mode", ["unknown", True, 1.5, 3, None])
def test_invalid_mode(mode):
    with pytest.raises(ValueError, match="valid distribution mode"):
        gym.make("procgen2/CoinRun-v0", distribution_mode=mode)
    with gym.make("procgen2/CoinRun-v0") as env:
        with pytest.raises(ValueError, match="valid distribution mode"):
            env.reset(options={"distribution_mode": mode})
