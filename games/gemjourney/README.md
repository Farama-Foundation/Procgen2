# GemJourney

Use `gym.make("procgen2/GemJourney-v0")` after importing `procgen2`.
Move in eight directions to collect the gems. The pig coasts when you
release the controls. Actions 9–14 launch a fox in the direction of travel.
You can fire once every five steps, with at most five foxes on screen.

Avoid crocodiles, the houses on the left and right, the birds that emerge
from them, and their projectiles. Foxes destroy birds. Crocodiles stop both
kinds of projectile. Each gem is worth 1 and collecting the last adds 10.

Easy mode has six gems, up to five crocodiles and at most three birds.
The other modes use a larger arena with ten gems, up to fifteen crocodiles
and at most eight birds.

Ported from [OpenAI Procgen's contest branch](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/procgen/src/games/gemjourney.cpp)
under the [MIT license](../../LICENSE). See the [upstream asset credits](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/ASSET_LICENSES.md)
for Ansimuz's Sunny Land art and Kenney's sprites.
