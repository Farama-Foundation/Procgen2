# Caterpillar

Use `gym.make("procgen2/Caterpillar-v0")` after importing `procgen2`.
Move within the bottom five rows and use actions 9–14 to fire upwards.
Only one laser can be in flight. Mushrooms block the ship and take four
hits to clear. Segments drop a row and reverse direction at mushrooms
and walls. Destroyed segments leave new mushrooms.

Each of the twelve segments scores 1 point. Destroying the last one
adds 12. The episode ends if a segment gets past you or you touch a
segment or spider. Spiders can be shot for no points.

Easy mode uses a 15×15 grid, slower segments, fewer mushrooms and no
spiders. The other modes use a 20×20 grid. At a split the new segment
uses its sampled free cell so the initial twelve cells are distinct.

Ported from [OpenAI Procgen's contest branch](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/procgen/src/games/caterpillar.cpp)
under the [MIT license](../../LICENSE). See the [upstream asset credits](https://github.com/openai/procgen/blob/89d273af4cab435e4c91cf9c033478c59e223578/ASSET_LICENSES.md)
for Ansimuz's Spaceship Shooter Environment art.
