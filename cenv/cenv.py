"""Gymnasium bindings for the CEnv shared library interface."""

import ctypes
import os
import shutil
import sys
import tempfile
from ctypes import (
    CDLL,
    POINTER,
    Structure,
    Union,
    c_bool,
    c_byte,
    c_char_p,
    c_double,
    c_float,
    c_int,
    c_int32,
    c_void_p,
    pointer,
    py_object,
    pythonapi,
)
from typing import Any, Literal

import gymnasium as gym
import numpy as np
from gymnasium.error import ClosedEnvironmentError
from gymnasium.utils.ezpickle import EzPickle

# Types
CENV_VALUE_TYPE_INT = 0
CENV_VALUE_TYPE_FLOAT = 1
CENV_VALUE_TYPE_DOUBLE = 2
CENV_VALUE_TYPE_BYTE = 3

CENV_VALUE_TYPE_BOX = 4
CENV_VALUE_TYPE_MULTI_DISCRETE = 5

CENV_VALUE_TYPE_TO_CTYPE = [
    c_int32,
    c_float,
    c_double,
    c_byte,
    # Space types
    c_float,
    c_int32,
]

CENV_PYTHON_TYPE_TO_VALUE_TYPE = {int: 0, float: 2}

CENV_NUMPY_DTYPE_TO_VALUE_TYPE = {
    np.dtype("int32"): 0,
    np.dtype("float32"): 1,
    np.dtype("float64"): 2,
    np.dtype("uint8"): 3,
}

CENV_VALUE_TYPE_TO_NUMPY_DTYPE = [
    np.int32,
    np.float32,
    np.float64,
    np.uint8,
    # Space
    np.float32,
    np.int32,
]


class CEnv_Value(Union):
    """Store a scalar from the native CEnv interface."""

    _fields_ = [("i", c_int32), ("f", c_float), ("d", c_double), ("b", c_byte)]


class CEnv_Value_Buffer(Union):
    """Point to a typed array shared with a native game."""

    _fields_ = [
        ("i", POINTER(c_int32)),
        ("f", POINTER(c_float)),
        ("d", POINTER(c_double)),
        ("b", POINTER(c_byte)),
    ]


class CEnv_Key_Value(Structure):
    """Pair a name and type with a buffer and its element count."""

    _fields_ = [
        ("key", c_char_p),
        ("value_type", c_int32),
        ("value_buffer_size", c_int32),
        ("value_buffer", CEnv_Value_Buffer),
    ]


class CEnv_Option(Structure):
    """Pass a named scalar option to a game during creation or reset."""

    _fields_ = [("name", c_char_p), ("value_type", c_int32), ("value", CEnv_Value)]


class CEnv_Make_Data(Structure):
    """Describe the observation and action spaces returned by cenv_make."""

    _fields_ = [
        ("observation_spaces_size", c_int32),
        ("observation_spaces", POINTER(CEnv_Key_Value)),
        ("action_spaces_size", c_int32),
        ("action_spaces", POINTER(CEnv_Key_Value)),
    ]


class CEnv_Reset_Data(Structure):
    """Expose the initial observations and info returned by cenv_reset."""

    _fields_ = [
        ("observations_size", c_int32),
        ("observations", POINTER(CEnv_Key_Value)),
        ("infos_size", c_int32),
        ("infos", POINTER(CEnv_Key_Value)),
    ]


class CEnv_Step_Data(Structure):
    """Expose a transition returned by cenv_step."""

    _fields_ = [
        ("observations_size", c_int32),
        ("observations", POINTER(CEnv_Key_Value)),
        ("reward", CEnv_Value),
        ("terminated", c_bool),
        ("truncated", c_bool),
        ("infos_size", c_int32),
        ("infos", POINTER(CEnv_Key_Value)),
    ]


class CEnv_Render_Data(Structure):
    """Describe the pixel buffer and frame dimensions returned by cenv_render."""

    _fields_ = [
        ("value_type", c_int32),
        ("value_buffer_width", c_int32),
        ("value_buffer_height", c_int32),
        ("value_buffer_channels", c_int32),
        ("value_buffer", CEnv_Value_Buffer),
    ]


# From https://stackoverflow.com/questions/4355524/getting-data-from-ctypes-array-into-numpy
def _make_nd_array(
    c_pointer, shape, dtype=np.float32, order: Literal["C", "F"] = "C", own_data=True
):
    """View a native buffer as an array, copying it by default before the next call."""
    arr_size = np.prod(shape) * np.dtype(dtype).itemsize
    buf_from_mem = pythonapi.PyMemoryView_FromMemory
    buf_from_mem.restype = py_object
    buf_from_mem.argtypes = (c_void_p, c_int, c_int)
    buffer = buf_from_mem(c_pointer, arr_size, 0x100)

    arr = np.ndarray(tuple(shape[:]), dtype, buffer, order=order)

    if own_data and not arr.flags.owndata:
        return arr.copy()

    return arr


def _put_value_buffer(arr: np.ndarray) -> CEnv_Value_Buffer:
    """Expose a contiguous action array through the matching CEnv pointer type."""
    type_index = CENV_NUMPY_DTYPE_TO_VALUE_TYPE[arr.dtype]

    c_arr_p = ctypes.POINTER(CENV_VALUE_TYPE_TO_CTYPE[type_index])

    buffer = CEnv_Value_Buffer()

    if type_index == 0:
        buffer.i = arr.ctypes.data_as(c_arr_p)
    elif type_index == 1:
        buffer.f = arr.ctypes.data_as(c_arr_p)
    elif type_index == 2:
        buffer.d = arr.ctypes.data_as(c_arr_p)
    elif type_index == 3:
        buffer.b = arr.ctypes.data_as(c_arr_p)

    return buffer


class CEnv(gym.Env, EzPickle):
    """Load one isolated instance of a native game and expose its Gymnasium API."""

    metadata = {
        "render_modes": ["human", "rgb_array", "single_rgb_array"],
        "render_fps": 15,
    }

    def __init__(
        self,
        lib_file_path: str,
        render_mode: str | None = None,
        options: dict[str, Any] | None = None,
        *,
        asset_root: str | None = None,
    ) -> None:
        """Load a private copy of the game library and initialize its spaces."""
        if render_mode is not None and render_mode not in self.metadata["render_modes"]:
            raise gym.error.UnsupportedMode(f"Unsupported render_mode {render_mode!r}")
        self.render_mode = render_mode

        # Each CEnv instance needs its own isolated copy of the shared library.
        #
        # On all major platforms dlopen/LoadLibrary de-duplicates by path: if
        # two Python objects call CDLL("same/path") they receive the same handle
        # and therefore share all C globals (game state, ECS, SDL surfaces, …).
        # Copying the library to a unique temp file forces the OS to create a
        # fresh address-space slot with independent globals, making SyncVectorEnv
        # with N envs behave correctly without any changes to the C++ code.
        lib_file_path = os.path.abspath(lib_file_path)
        if asset_root is not None:
            asset_root = os.path.abspath(asset_root)
        # Workers must load their own library from the original path, even if
        # the sender has closed its private copy or changed working directory.
        EzPickle.__init__(
            self,
            lib_file_path,
            render_mode=render_mode,
            options=options.copy() if options is not None else None,
            asset_root=asset_root,
        )

        self._tmp_dir = tempfile.TemporaryDirectory()
        private_lib = os.path.join(self._tmp_dir.name, os.path.basename(lib_file_path))

        # Configure the private copy before cenv_make loads the first textures.
        self.lib: CDLL | None = None
        try:
            shutil.copy2(lib_file_path, private_lib)
            if sys.platform == "darwin":
                # Keep the wheel's @loader_path dependency next to the copy.
                # All environments must use the same Cocoa implementation.
                sdl = os.path.join(os.path.dirname(lib_file_path), "libSDL3.0.dylib")
                if os.path.isfile(sdl):
                    os.symlink(
                        sdl, os.path.join(self._tmp_dir.name, os.path.basename(sdl))
                    )
            self.lib = CDLL(private_lib)
            if asset_root is not None:
                set_root = getattr(self.lib, "cenv_set_asset_root", None)
                if set_root is None:
                    raise RuntimeError(
                        f"{lib_file_path} lacks cenv_set_asset_root. Rebuild the game library."
                    )
                set_root.argtypes = [c_char_p]
                set_root.restype = None
                set_root(asset_root.encode("utf-8"))
        except (OSError, RuntimeError):
            self._release_library()
            raise

        # Set up functions for Python
        self.lib.cenv_get_env_version.argtypes = []
        self.lib.cenv_get_env_version.restype = c_int32

        self.lib.cenv_make.argtypes = [c_char_p, POINTER(CEnv_Option), c_int32]
        self.lib.cenv_make.restype = c_int32

        self.lib.cenv_reset.argtypes = [POINTER(CEnv_Option), c_int32]
        self.lib.cenv_reset.restype = c_int32

        self.lib.cenv_step.argtypes = [POINTER(CEnv_Key_Value), c_int32]
        self.lib.cenv_step.restype = c_int32

        self.lib.cenv_render.argtypes = []
        self.lib.cenv_render.restype = c_int32

        self.lib.cenv_close.argtypes = []
        self.lib.cenv_close.restype = None

        # Get pointers to globals
        self.c_make_data = CEnv_Make_Data.in_dll(self.lib, "make_data")
        self.c_reset_data = CEnv_Reset_Data.in_dll(self.lib, "reset_data")
        self.c_step_data = CEnv_Step_Data.in_dll(self.lib, "step_data")
        self.c_render_data = CEnv_Render_Data.in_dll(self.lib, "render_data")

        c_options = None
        num_options = 0

        if options is not None:
            num_options = len(options)

            c_options = (CEnv_Option * num_options)()

            for i, (k, v) in enumerate(options.items()):
                c_options[i].name = bytes(k, encoding="ascii")

                value_type = CENV_PYTHON_TYPE_TO_VALUE_TYPE[type(v)]

                c_options[i].value_type = c_int32(value_type)
                c_options[i].value = CEnv_Value(CENV_VALUE_TYPE_TO_CTYPE[value_type](v))

        ret = self.lib.cenv_make(
            (render_mode or "").encode("ascii"), c_options, c_int32(num_options)
        )

        if ret != 0:
            self._release_library()
            raise RuntimeError(f"cenv_make failed with error code {ret}")

        # ---- Observation spaces ----
        # make_data gives us the BOUNDS (low/high scalars or nvec).
        # The actual observation SHAPE and DTYPE come from reset_data, which
        # is fully initialised by cenv_make even before the first cenv_reset.
        obs_spaces = {}

        for i in range(self.c_make_data.observation_spaces_size):
            space_type = int(self.c_make_data.observation_spaces[i].value_type)
            bounds_size = int(self.c_make_data.observation_spaces[i].value_buffer_size)
            c_bounds_p = self.c_make_data.observation_spaces[i].value_buffer.b

            bounds_arr = _make_nd_array(
                c_bounds_p,
                (bounds_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[space_type],
            )

            key = self.c_make_data.observation_spaces[i].key.decode()

            if space_type == CENV_VALUE_TYPE_MULTI_DISCRETE:
                space = gym.spaces.MultiDiscrete(bounds_arr.astype(np.int64))
            else:
                # BOX: bounds_arr stores [low, high] scalars; real shape/dtype
                # come from the pre-allocated observation slot in reset_data.
                obs_dtype = CENV_VALUE_TYPE_TO_NUMPY_DTYPE[
                    int(self.c_reset_data.observations[i].value_type)
                ]
                obs_size = int(self.c_reset_data.observations[i].value_buffer_size)

                low = np.full((obs_size,), bounds_arr[0], dtype=obs_dtype)
                high = np.full(
                    (obs_size,), bounds_arr[bounds_size // 2], dtype=obs_dtype
                )

                space = gym.spaces.Box(low=low, high=high, dtype=obs_dtype)

            obs_spaces[key] = space

        self.observation_space = gym.spaces.Dict(obs_spaces)

        # ---- Action spaces ----
        act_spaces = {}

        for i in range(self.c_make_data.action_spaces_size):
            space_type = int(self.c_make_data.action_spaces[i].value_type)
            bounds_size = int(self.c_make_data.action_spaces[i].value_buffer_size)
            c_bounds_p = self.c_make_data.action_spaces[i].value_buffer.b

            bounds_arr = _make_nd_array(
                c_bounds_p,
                (bounds_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[space_type],
            )

            key = self.c_make_data.action_spaces[i].key.decode()

            if space_type == CENV_VALUE_TYPE_MULTI_DISCRETE:
                space = gym.spaces.MultiDiscrete(bounds_arr.astype(np.int64))
            else:
                low = bounds_arr[: bounds_size // 2]
                high = bounds_arr[bounds_size // 2 :]
                space = gym.spaces.Box(low=low, high=high)

            act_spaces[key] = space

        self.action_space = gym.spaces.Dict(act_spaces)

    def _require_open(self) -> CDLL:
        """Return the game library while its native state is still available."""
        if self.lib is None:
            raise ClosedEnvironmentError(
                "This environment is closed. Create a new instance to continue."
            )
        return self.lib

    def step(
        self, action: int | np.integer | np.ndarray | dict[str, np.ndarray]
    ) -> tuple[dict[str, np.ndarray], float, bool, bool, dict[str, Any]]:
        """Advance the game by one action and copy the resulting observations."""
        lib = self._require_open()
        c_actions = None
        num_actions = 1

        if isinstance(action, (int, np.integer)):
            # Single integer action — wrap as a one-element CEnv_Key_Value array
            c_action = c_int32(int(action))

            c_value_buffer = CEnv_Value_Buffer()
            c_value_buffer.i = pointer(c_action)

            c_actions = (CEnv_Key_Value * 1)()
            c_actions[0].key = b"action"
            c_actions[0].value_type = c_int32(CENV_VALUE_TYPE_INT)
            c_actions[0].value_buffer_size = c_int32(1)
            c_actions[0].value_buffer = c_value_buffer
        elif isinstance(action, np.ndarray):
            action = np.ascontiguousarray(action)

            type_index = CENV_NUMPY_DTYPE_TO_VALUE_TYPE[action.dtype]

            c_value_buffer = CEnv_Value_Buffer()
            c_value_buffer.b = action.ctypes.data_as(ctypes.POINTER(c_byte))

            c_actions = (CEnv_Key_Value * 1)()
            c_actions[0].key = b"action"
            c_actions[0].value_type = c_int32(type_index)
            c_actions[0].value_buffer_size = c_int32(len(action))
            c_actions[0].value_buffer = c_value_buffer
        elif isinstance(action, dict):
            num_actions = len(action)

            c_actions = (CEnv_Key_Value * num_actions)()

            for i, (k, v) in enumerate(action.items()):
                v = np.ascontiguousarray(v)
                # int64 is not part of the cenv protocol; downcast to int32
                # (MultiDiscrete.sample() returns int64 on most platforms)
                if v.dtype == np.int64:
                    v = v.astype(np.int32)
                c_actions[i].key = bytes(k, encoding="ascii")
                c_actions[i].value_type = c_int32(
                    CENV_NUMPY_DTYPE_TO_VALUE_TYPE[v.dtype]
                )
                c_actions[i].value_buffer_size = c_int32(len(v))
                c_actions[i].value_buffer = _put_value_buffer(v)

        else:
            raise TypeError(
                f"Expected an integer, NumPy array or action dictionary, got {type(action).__name__}."
            )

        ret = lib.cenv_step(c_actions, c_int32(num_actions))

        if ret != 0:
            raise RuntimeError(f"cenv_step failed with error code {ret}")
        if self.render_mode == "human":
            self._render_frame(lib)

        # Create observation
        observation = {}

        for i in range(self.c_step_data.observations_size):
            value_type = int(self.c_step_data.observations[i].value_type)
            value_buffer_size = int(self.c_step_data.observations[i].value_buffer_size)
            c_buffer_p = self.c_step_data.observations[i].value_buffer.b

            arr = _make_nd_array(
                c_buffer_p,
                (value_buffer_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[value_type],
            )

            observation[self.c_step_data.observations[i].key.decode()] = arr

        info = {}

        for i in range(self.c_step_data.infos_size):
            value_type = int(self.c_step_data.infos[i].value_type)
            value_buffer_size = int(self.c_step_data.infos[i].value_buffer_size)
            c_buffer_p = self.c_step_data.infos[i].value_buffer.b

            arr = _make_nd_array(
                c_buffer_p,
                (value_buffer_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[value_type],
            )

            info[self.c_step_data.infos[i].key.decode()] = arr

        reward = float(self.c_step_data.reward.f)
        terminated = bool(self.c_step_data.terminated)
        truncated = bool(self.c_step_data.truncated)

        return (observation, reward, terminated, truncated, info)

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
        """Start an episode and pass any seed and options to the game."""
        lib = self._require_open()
        super().reset(seed=seed)

        c_options = None
        num_options = 0

        # Merge seed into options dict so the C side can consume it
        merged: dict[str, Any] = {}
        if seed is not None:
            merged["seed"] = seed
        if options is not None:
            merged.update(options)

        if merged:
            num_options = len(merged)

            c_options = (CEnv_Option * num_options)()

            for i, (k, v) in enumerate(merged.items()):
                c_options[i].name = bytes(k, encoding="ascii")

                value_type = CENV_PYTHON_TYPE_TO_VALUE_TYPE[type(v)]

                c_options[i].value_type = c_int32(value_type)
                c_options[i].value = CEnv_Value(CENV_VALUE_TYPE_TO_CTYPE[value_type](v))

        ret = lib.cenv_reset(c_options, c_int32(num_options))

        if ret != 0:
            raise RuntimeError(f"cenv_reset failed with error code {ret}")
        if self.render_mode == "human":
            self._render_frame(lib)

        # Create observation
        observation = {}

        for i in range(self.c_reset_data.observations_size):
            value_type = int(self.c_reset_data.observations[i].value_type)
            value_buffer_size = int(self.c_reset_data.observations[i].value_buffer_size)
            c_buffer_p = self.c_reset_data.observations[i].value_buffer.b

            arr = _make_nd_array(
                c_buffer_p,
                (value_buffer_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[value_type],
            )

            observation[self.c_reset_data.observations[i].key.decode()] = arr

        info = {}

        for i in range(self.c_reset_data.infos_size):
            value_type = int(self.c_reset_data.infos[i].value_type)
            value_buffer_size = int(self.c_reset_data.infos[i].value_buffer_size)
            c_buffer_p = self.c_reset_data.infos[i].value_buffer.b

            arr = _make_nd_array(
                c_buffer_p,
                (value_buffer_size,),
                dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[value_type],
            )

            info[self.c_reset_data.infos[i].key.decode()] = arr

        return (observation, info)

    @staticmethod
    def _render_frame(lib: CDLL) -> None:
        ret = lib.cenv_render()
        if ret != 0:
            raise RuntimeError(f"cenv_render failed with error code {ret}")

    def render(self) -> np.ndarray | None:
        """Return a copy of the RGB frame. Human mode displays on reset and step."""
        lib = self._require_open()
        if self.render_mode is None:
            raise gym.error.Error(
                "render() requires render_mode='rgb_array' or 'human' at construction."
            )
        if self.render_mode == "human":
            return None

        self._render_frame(lib)
        value_type = self.c_render_data.value_type
        value_buffer_size = (
            self.c_render_data.value_buffer_height
            * self.c_render_data.value_buffer_width
            * self.c_render_data.value_buffer_channels
        )
        c_buffer_p = self.c_render_data.value_buffer.b

        arr = _make_nd_array(
            c_buffer_p,
            (value_buffer_size,),
            dtype=CENV_VALUE_TYPE_TO_NUMPY_DTYPE[value_type],
        )

        return arr.reshape(
            self.c_render_data.value_buffer_height,
            self.c_render_data.value_buffer_width,
            self.c_render_data.value_buffer_channels,
        )

    def close(self) -> None:
        """Release native resources and remove the per-instance library copy."""
        if self.lib is None:
            return
        self.lib.cenv_close()
        self._release_library()

    def _release_library(self) -> None:
        """Release the private DLL before deleting its file on Windows."""
        lib, self.lib = self.lib, None
        if sys.platform == "win32" and lib is not None:
            from _ctypes import FreeLibrary

            FreeLibrary(lib._handle)

        self._tmp_dir.cleanup()
