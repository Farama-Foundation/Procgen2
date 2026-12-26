# Development

## Installing a native wheel

Use Python 3.11 or newer. Download the artifact that matches your Python
interpreter from [the wheel workflow](https://github.com/Farama-Foundation/Procgen2/actions/workflows/wheels.yml).

| Platform   | Architecture   | Artifact                 |
|------------|----------------|--------------------------|
| Linux      | x86-64         | `wheel-ubuntu-latest`    |
| Linux      | ARM64          | `wheel-ubuntu-24.04-arm` |
| macOS      | Apple silicon  | `wheel-macos-latest`     |
| Windows    | x86-64         | `wheel-windows-latest`   |
| Windows    | ARM64          | `wheel-windows-11-arm`   |

On Windows, run `python -c "import sysconfig; print(sysconfig.get_platform())"`.
Choose x86-64 for `win-amd64` or ARM64 for `win-arm64`.

Unzip it and pass the extracted `.whl` file to `python -m pip install`. The
wheel contains all 16 games, their PNG assets and SDL libraries. It uses the
C ABI, so all supported Python versions on a platform can use the same wheel.

## Building a wheel or installing from source

Install a C and C++ toolchain (MSVC with C++20 on Windows or GCC/Clang with
C++14 on Linux and macOS). Run `python -m pip install .` at the
repository root to build and install the package. To keep the source archive
and wheel for later use, run the following commands in a fresh checkout.

```bash
python -m pip install build
python -m build
```

For desktop windows on Linux, install the X11 and Xext development headers
before building (on Ubuntu, `sudo apt install libx11-dev libxext-dev`).
Headless training and RGB recording work without a display server.

The build backend uses CMake 3.24 or newer. It downloads SDL 3.4.22 and
SDL_image 3.4.10 and checks their SHA-256 hashes before compiling them.
For an offline build with the build tools installed, set `CMAKE_ARGS` to
`-DFETCHCONTENT_SOURCE_DIR_SDL3=/path/to/SDL -DFETCHCONTENT_SOURCE_DIR_SDL3_IMAGE=/path/to/SDL_image`
using the corresponding unpacked releases, then run `python -m build --no-isolation`.

CI builds each platform wheel from the same source archive and runs the full
suite in isolated environments. To check a local wheel, install it and
`pytest` into a new virtual environment, leave the checkout and run
`python -I -m pytest --import-mode=importlib /path/to/Procgen2/tests`.

## Developing individual games

Use Python 3.11 or newer, a C++14 compiler, [CMake](https://cmake.org/) 3.13 or newer,
[SDL3](https://www.libsdl.org/) and [SDL3_image](https://github.com/libsdl-org/SDL_image).
CI builds the games on Linux (x86-64 and ARM64) and macOS (Apple silicon).

- On Ubuntu 26.04, install the build tools with `sudo apt install build-essential cmake libsdl3-dev libsdl3-image-dev`.
- On macOS with the command line tools installed, run `brew install cmake sdl3 sdl3_image`.

From the repository root, install the Python package in a virtual environment.
The editable install brings in Gymnasium and NumPy 2.1 or newer. Build each
native library under `games/<game>/build/` where its Gymnasium wrapper looks for it.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
for game in games/*; do
    cmake -S "$game" -B "$game/build" -DCMAKE_BUILD_TYPE=Release
    cmake --build "$game/build" --parallel 4
done
```

## Loading a game from Python

Importing `procgen2` registers all the games with Gymnasium. The wrappers
locate textures relative to the installation, so you can start Python in
any working directory. To test a wheel, leave the checkout first.

```python
import gymnasium as gym
import procgen2

print(sorted(key for key in gym.registry if key.startswith("procgen2/")))
with gym.make("procgen2/CoinRun-v0", render_mode="rgb_array") as env:
    obs, info = env.reset(seed=42)
    screen = obs["screen"].reshape(64, 64, 3)
    frame = env.render()
```

## Displaying and recording a game

All games accept `render_mode="human"` to open an SDL window. Run this on
the main thread. The window updates on reset and each step at up to 15 frames
per second. Calling `env.render()` in this mode returns `None`.

```python
import gymnasium as gym
import procgen2

with gym.make("procgen2/Maze-v0", render_mode="human") as env:
    env.reset(seed=42)
    for _ in range(150):
        _, _, terminated, truncated, _ = env.step(env.action_space.sample())
        if terminated or truncated:
            break
```

Use `render_mode="rgb_array"` to get a separate `uint8` array on each
`env.render()` call. The default shape is `(512, 512, 3)`. Pass `width` and
`height` to `gym.make` to change the frame size. The 64 × 64 observation
stays the same. The older `"single_rgb_array"` name remains an alias.
Omit the mode for training without rendering. Calling `render()` without
a mode raises a Gymnasium error.

To save a clip, install MoviePy with `python -m pip install moviepy` and
wrap an RGB environment with Gymnasium’s `RecordVideo`. Closing the
wrapper finishes writing the video.

```python
import gymnasium as gym
import procgen2

env = gym.make("procgen2/BigFish-v0", render_mode="rgb_array")
with gym.wrappers.RecordVideo(env, video_folder="videos") as recorder:
    recorder.reset(seed=42)
    for _ in range(150):
        _, _, terminated, truncated, _ = recorder.step(recorder.action_space.sample())
        if terminated or truncated:
            break
```

## CEnv

The Gymnasium wrappers load the native libraries through CEnv. The
[CEnv usage guide](https://github.com/Farama-Foundation/Procgen2/blob/main/cenv/USAGE_GUIDE.md)
describes the C calling convention and the data exchanged with Python.

For direct CEnv use, the top-level CMake project builds the games under
`build/games/<game>/`. This is the layout used by `interactive_viewer.py` on
Linux. It differs from the per-game layout used by `gym.make`.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
```

## Implementing a game

New games should roughly mimic the structure and style of the CoinRun implementation, which uses an Entity Component System (ECS). See the [development guide](https://github.com/Farama-Foundation/Procgen2/blob/main/DEV_GUIDE.md) for a walkthrough.

## Running the CI checks locally

After building the games, use the same virtual environment and repository root.

```bash
python -m pip install 'pytest>=8' pyright pre-commit
SDL_VIDEO_DRIVER=dummy python -m pytest
pyright
pre-commit run --all-files
```

## Reproducing an episode

Record the versioned environment ID, constructor options, reset seed and actions.
Use the same Procgen2 revision, native build, platform and dependency versions.
Call `env.reset(seed=42)` to seed level generation. If you sample actions, also
call `env.action_space.seed(29)` before sampling. The action space has its own
random number generator.

The tests reconstruct each game and check for exact agreement on the initial
observation and up to ten steps, including pixels, rewards and episode flags.
Results can differ across platforms or library versions.

The unwrapped Gymnasium environment uses `EzPickle` to save its constructor
arguments. Loading it creates a fresh game. To resume an episode, reset with
the original seed and replay the recorded actions. Only load trusted pickle
data and use the same software versions and assets.
