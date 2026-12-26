# Development

## Building the games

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

Run Python from the repository root so the games can read `assets/`.
Importing `procgen2` registers all the games with Gymnasium.

```python
import gymnasium as gym
import procgen2

print(sorted(key for key in gym.registry if key.startswith("procgen2/")))
with gym.make("procgen2/CoinRun-v0", render_mode="single_rgb_array") as env:
    obs, info = env.reset(seed=42)
    screen = obs["screen"].reshape(64, 64, 3)
    frame = env.render()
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
