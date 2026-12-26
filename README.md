[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Wheels](https://img.shields.io/github/actions/workflow/status/Farama-Foundation/Procgen2/wheels.yml?branch=main&label=wheels)](https://github.com/Farama-Foundation/Procgen2/actions/workflows/wheels.yml)
[![Tests](https://img.shields.io/github/actions/workflow/status/Farama-Foundation/Procgen2/run-pytest.yml?branch=main&label=tests)](https://github.com/Farama-Foundation/Procgen2/actions/workflows/run-pytest.yml)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230.svg)](https://github.com/astral-sh/ruff)

<p align="center">
  <a href="https://procgen2.farama.org/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Farama-Foundation/Procgen2/main/docs/_static/img/procgen2-text-transparent-white.png">
      <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Farama-Foundation/Procgen2/main/docs/_static/img/procgen2-text-transparent.png">
      <img alt="Procgen2" src="https://raw.githubusercontent.com/Farama-Foundation/Procgen2/main/docs/_static/img/procgen2-text-transparent.png" width="500px">
    </picture>
  </a>
</p>

Procgen2 is a community rewrite of [OpenAI’s Procgen](https://github.com/openai/procgen) that brings procedurally generated games to the [Gymnasium](https://gymnasium.farama.org/) API.

[Documentation](https://procgen2.farama.org/) · [Build from source](https://procgen2.farama.org/main/development/) · [Contribute to docs](docs/README.md) · [Issues](https://github.com/Farama-Foundation/Procgen2/issues) · [Farama Discord](https://discord.gg/PfR7a79FpQ)

## Getting started

Use Python 3.11 or newer. The `procgen2` package currently on PyPI contains
an older implementation. To install this rewrite, download the wheel for
your platform from a successful [native wheel build](https://github.com/Farama-Foundation/Procgen2/actions/workflows/wheels.yml),
unzip the artifact and run `python -m pip install path/to/file.whl`.

Wheels cover Linux and Windows on x86-64 and ARM64, plus macOS on Apple
silicon. Each includes the games, SDL and textures. You can also
[build from source](docs/development.md). Run this example from outside the
checkout to use the installed wheel.

```python
import gymnasium as gym
import procgen2  # Register the games.

with gym.make("procgen2/CoinRun-v0") as env:
    obs, info = env.reset(seed=42)
    env.action_space.seed(29)
    obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
    screen = obs["screen"].reshape(64, 64, 3)
    print(screen.shape, reward)
```

Use `sorted(key for key in gym.registry if key.startswith("procgen2/"))` after importing Procgen2 to list the available games.

## Project background

The project began as a maintained fork of Procgen and grew into a rewrite to address memory leaks, performance, and maintainability. Early work is available in [Procgen-Staging](https://github.com/Farama-Foundation/Procgen-Staging).

Procgen2 also includes evaluation environments from OpenAI’s [contest-envs branch](https://github.com/openai/procgen/tree/contest-envs). Each port includes gameplay notes in its [game directory](games).

