# Working on Procgen2

## Setup and checks

- Follow [the source build guide](docs/development.md) for Python, CMake, SDL3
  and SDL3_image. Use an editable install and run from the repository root so
  the native games can find `assets/`.
- Rebuild the game you changed, for example
  `cmake --build games/coinrun/build --parallel 4`. The Gymnasium wrappers
  load libraries from `games/<game>/build/`. A top-level build alone leaves
  them in a different directory.
- Run `SDL_VIDEO_DRIVER=dummy python -m pytest -k CoinRun` for a focused test.
  For shared changes, build all games and run `SDL_VIDEO_DRIVER=dummy python -m pytest`.
  Pytest collects `tests/`. The top-level viewer and smoke scripts are manual.
- Run `pyright` and `pre-commit run --all-files`. The hooks use Ruff for
  linting and formatting. For docs changes, see [docs/README.md](docs/README.md)
  and build both the HTML and Markdown outputs.

## Making changes

- Follow [CoinRun's C++ conventions](DEV_GUIDE.md) for new games. Keep the
  native declarations in `cenv/cenv.h` and the ctypes bindings in `cenv/cenv.py`
  in sync. Rebuild affected libraries after changing headers.
- Register games in `procgen2/__init__.py` and add their IDs to
  `tests/test_envs.py`. Check whether changes to levels, observations, actions
  or rewards need a new environment version. Document any change to seeded
  behavior and test it with fixed actions.
- Keep pull requests focused. Include the platforms and checks you ran.
  Leave build outputs, generated docs and virtual environments out of commits.
