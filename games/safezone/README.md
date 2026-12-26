# SafeZone

Use `gym.make("procgen2/SafeZone-v0")` after importing `procgen2`.
Turn with left and right, thrust with up, and reverse at reduced power
with down. The ship coasts between inputs.

A row of turrets enters from a random edge every 75 steps. Watch the gaps
and steer into a safe lane before the turrets fire. Hitting a turret or a
flame ends the episode. Each green pickup scores 1 and the fifth awards
a further 5 points. The top-right markers show how many you have collected.

Easy mode uses a smaller arena, larger targets and slower flames. Hard,
extreme and memory use the standard contest settings.

Ported from [OpenAI Procgen's contest branch](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/procgen/src/games/safezone.cpp)
under the [MIT license](../../LICENSE). See the [upstream asset credits](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/ASSET_LICENSES.md)
for Kenney and the space backgrounds.
