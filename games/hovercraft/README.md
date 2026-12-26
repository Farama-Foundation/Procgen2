# Hovercraft

Use `gym.make("procgen2/Hovercraft-v0")` after importing `procgen2`.
Steer left and right and tap up to counter gravity. Actions 2, 5 and 8
apply lift. The craft earns 0.005 per step and 1 for each small heart.
After 500 steps, reach the large heart for 10 more points before the
closing wall arrives. The floor, ceiling, blades and walls end the episode.

Easy mode halves gravity, lift and scrolling speed and fixes the ship and
scenery. The other distributions use the faster course. A seeded horizontal
offset varies the starting view of the scrolling background on that course.

Ported from [OpenAI Procgen's contest branch](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/procgen/src/games/hovercraft.cpp)
under the [MIT license](../../LICENSE). The [upstream asset credits](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/ASSET_LICENSES.md)
include Kenney and Nidhoggn's battle backgrounds.
