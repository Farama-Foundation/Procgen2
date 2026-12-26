"""Exercise the C ABI without reloading the shared library between calls."""

import gymnasium as gym
import numpy as np

import procgen2


def check_native_lifecycle(env_id: str, action: int) -> None:
    # Gymnasium normally loads a fresh library per instance. Keep one handle
    # alive to exercise native teardown, including the replacement-make path.
    with gym.make(env_id, render_mode="single_rgb_array", width=128, height=96) as env:
        game = env.unwrapped
        assert isinstance(game, procgen2._ProcGen2Env)
        native = game._env
        lib = native.lib
        assert lib is not None
        initial, _ = native.reset(seed=42)
        expected = native.step(action)
        frame = native.render()
        assert isinstance(frame, np.ndarray) and frame.shape == (96, 128, 3)

        lib.cenv_close()
        assert not native.c_make_data.action_spaces
        assert not native.c_reset_data.observations
        assert not native.c_step_data.observations
        assert not native.c_render_data.value_buffer.b
        lib.cenv_close()

        # First reopen a closed instance, then replace the active one.
        for _ in range(2):
            assert lib.cenv_make(b"single_rgb_array", None, 0) == 0
            np.testing.assert_equal(native.reset(seed=42)[0], initial)
            np.testing.assert_equal(native.step(action), expected)
            frame = native.render()
            assert isinstance(frame, np.ndarray) and frame.shape == (512, 512, 3)
            assert frame.any()
