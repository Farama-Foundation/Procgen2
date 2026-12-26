# Development

This page covers building Procgen2 from source and where to find the guides for implementing games.

## Building the games

The games depend on [SDL3](https://www.libsdl.org/) and the [SDL3_image](https://github.com/libsdl-org/SDL_image) extension. On Linux, both are likely available from your package manager. The games are built with [CMake](https://cmake.org/).

To build every game, run the following from the repository root:

```bash
mkdir build
cd build
cmake ..
cmake --build .
```

Each game is compiled to a shared library under `build/games/<game>/` (`.so` on Linux, `.dylib` on macOS, `.dll` on Windows).

## Loading a game from Python

Compiled games are loaded from Python with `CEnv`, which exposes them as Gymnasium environments:

```python
from cenv.cenv import CEnv

env = CEnv("build/games/caveflyer/libCaveFlyer.so", options={"width": 512, "height": 512})
obs, info = env.reset()
```

See `interactive_viewer.py` in the repository root for a complete example that plays a game with the keyboard.

## CEnv

CEnv is the interface that lets environments be implemented in a compiled language and called from Python. Any language that can produce a shared library using the C calling convention will work. See the [CEnv usage guide](https://github.com/Farama-Foundation/Procgen2/blob/main/cenv/USAGE_GUIDE.md) for the full interface.

## Implementing a game

New games should roughly mimic the structure and style of the Coinrun implementation, which uses an Entity Component System (ECS). See the [development guide](https://github.com/Farama-Foundation/Procgen2/blob/main/DEV_GUIDE.md) for a walkthrough.

## Running the CI checks locally

From the repository root, with SDL3 and SDL3_image installed, build the two
registered games in the directories used by the Gymnasium wrappers. Run the
following commands in an activated Python 3.11+ virtual environment. Procgen2
requires NumPy 2.1 or newer.

```bash
for game in coinrun climber; do
    cmake -S "games/$game" -B "games/$game/build" -DCMAKE_BUILD_TYPE=Release
    cmake --build "games/$game/build" --parallel
done
python -m pip install -e . 'pytest>=8' pre-commit
SDL_VIDEO_DRIVER=dummy python -m pytest
pre-commit run --all-files
```

CI also tests the full development install (`python -m pip install -e '.[dev]'`)
and compiles all seven games using the root CMake project described above.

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
