import gymnasium as gym
import numpy as np

from .native_lifecycle import check_native_lifecycle

ENV_ID = "procgen2/Chaser-v0"


def test_chaser_native_lifecycle():
    check_native_lifecycle(ENV_ID, action=5)


def test_chaser_waits_for_tile_center_before_turning():
    with gym.make(ENV_ID, render_mode="rgb_array", width=256, height=256) as env:

        def play(seed, *actions):
            env.reset(seed=seed)
            for action in actions:
                _, _, terminated, truncated, _ = env.step(action)
                assert not terminated and not truncated
            frame = env.render()
            assert isinstance(frame, np.ndarray)
            return frame

        # Maze layouts vary across platforms. Find a start with two open axes.
        for seed in range(32):
            idle = play(seed, 4)
            horizontal = next(
                (a for a in (1, 7) if not np.array_equal(play(seed, a), idle)), None
            )
            vertical = next(
                (a for a in (3, 5) if not np.array_equal(play(seed, a), idle)), None
            )
            if horizontal is not None and vertical is not None:
                break
        else:
            raise AssertionError("Expected an open corner in the seeded mazes")

        # After one step the agent is 0.2 tiles past the center. A turn must
        # stay queued instead of snapping the agent back to the previous tile.
        np.testing.assert_array_equal(
            play(seed, horizontal, vertical), play(seed, horizontal, horizontal)
        )
