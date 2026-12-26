import gymnasium as gym
import numpy as np

from .native_lifecycle import check_native_lifecycle


def test_maze_native_lifecycle():
    check_native_lifecycle("procgen2/Maze-v0", action=7)


def test_maze_special_actions_move_at_most_one_cell():
    # These actions have rightward intent. Use a normal right step as the
    # reference across levels so both open paths and walls are exercised.
    with gym.make("procgen2/Maze-v0") as env:
        for seed in range(8):
            env.reset(seed=seed)
            right = env.step({"action": np.array([7])})
            for action in range(9, 15):
                env.reset(seed=seed)
                np.testing.assert_equal(env.step({"action": np.array([action])}), right)
