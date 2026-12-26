// Adapted from OpenAI Procgen, contest-envs, games/caterpillar.cpp (MIT).
#include "../../native/contest.h"

namespace contest {
namespace {

constexpr int segment_count = 12;
constexpr int player_rows = 5;

struct Segment {
    Body body;
    int direction;
};

class Caterpillar : public Game {
    Sprite desert{"caterpillar/desert-background.png"};
    Sprite ships[2] = {"caterpillar/ship-0-2.png", "caterpillar/ship-1-2.png"};
    Sprite lasers[2] = {"caterpillar/laser-bolts-1-0.png", "caterpillar/laser-bolts-1-1.png"};
    Sprite bugs[2] = {"caterpillar/enemy-small-0-0.png", "caterpillar/enemy-small-0-1.png"};
    Sprite spiders[2] = {"caterpillar/enemy-medium-0-0.png", "caterpillar/enemy-medium-0-1.png"};
    Sprite mushrooms[4] = {"caterpillar/power-up-0-0.png", "caterpillar/power-up-0-1.png",
                           "caterpillar/power-up-1-0.png", "caterpillar/power-up-1-1.png"};
    Sprite explosions[5] = {"misc_assets/explosion1.png", "misc_assets/explosion2.png",
                            "misc_assets/explosion3.png", "misc_assets/explosion4.png",
                            "misc_assets/explosion5.png"};

    int dimension;
    float speed;
    std::vector<int> health;
    std::vector<Segment> segments;
    Body laser{}, spider{}, explosion{};
    bool firing, spider_active;
    int last_fire, spider_birth, explosion_age;

    bool blocked(int x, int y) const {
        return Game::solid(x, y) || health[y * dimension + x] != 0;
    }

    // Only the ship is confined to the bottom five rows.
    bool solid(int x, int y) const override {
        return y >= player_rows || blocked(x, y);
    }

    int random_direction() { return uniform() < 0.5f ? -1 : 1; }

    void spawn_segments() {
        segments.clear();
        std::vector<int> unused;
        for (int x = 1; x < dimension - 1; ++x)
            unused.push_back(x);

        int direction = random_direction();
        int x = 1 + random_index(dimension - 2 - segment_count);
        if (direction > 0)
            x += segment_count;
        for (int i = 0; i < segment_count; ++i) {
            auto cell = std::find(unused.begin(), unused.end(), x);
            if (cell == unused.end() || uniform() < 0.1f) {
                direction = random_direction();
                cell = unused.begin() + random_index(int(unused.size()));
            }
            // A split starts on the newly sampled cell, with no duplicate segments.
            x = *cell;
            unused.erase(cell);
            segments.push_back({{x + 0.5f, size - 0.5f, 0.5f, 0.5f, direction * speed}, direction});
            x -= direction;
        }
    }

    void reset() override {
        dimension = easy ? 15 : 20;
        start_level(dimension, 1);
        speed = easy ? 0.25f : 0.5f;
        firing = spider_active = false;
        last_fire = spider_birth = 0;
        explosion_age = 5;
        const int px = 1 + random_index(dimension - 1);
        const int py = 1 + random_index(player_rows - 1);
        player = {px + 0.5f, py + 0.5f, 0.4f * ships[0].aspect, 0.4f};
        health.assign(static_cast<std::size_t>(dimension) * dimension, 0);
        const int attempts = 5 + random_index((easy ? 24 : 64) - 4);
        for (int i = 0; i < attempts; ++i) {
            const int x = random_index(dimension);
            const int y = 1 + random_index(dimension - 2);
            if (y != player_rows && (x != px || y != py))
                health[y * dimension + x] = 4;
        }
        spawn_segments();
    }

    void move_segment(Segment& segment) {
        Body& body = segment.body;
        body.advance();
        // Both speeds divide a tile exactly. Turn only at the center of a cell.
        const int x = int(body.x), y = int(body.y);
        if (body.x != x + 0.5f || body.y != y + 0.5f)
            return;
        if (body.vy < 0)
            segment.direction *= -1;
        const bool descend = blocked(x + segment.direction, y);
        body.vx = descend ? 0 : segment.direction * speed;
        body.vy = descend ? -speed : 0;
    }

    void damage_mushrooms() {
        for (int x = int(laser.x - laser.rx); x <= int(laser.x + laser.rx); ++x) {
            for (int y = int(laser.y - laser.ry); y <= int(laser.y + laser.ry); ++y) {
                if (!Game::solid(x, y) && health[y * dimension + x] > 0) {
                    --health[y * dimension + x];
                    firing = false;
                }
            }
        }
    }

    void update_spider(Transition& result) {
        if (spider_active) {
            spider.advance();
            if (spider.outside(size)) {
                spider_active = false;
            } else if (firing && laser.overlaps(spider, -0.2f)) {
                firing = spider_active = false;
                explosion = {spider.x, spider.y, spider.rx / 2, spider.rx / 2};
                explosion_age = 0;
            } else {
                if (player.overlaps(spider))
                    result.terminal = true;
                if ((tick - spider_birth) % 30 == 0) {
                    spider.vx = 0.1f * (random_index(3) - 1);
                    spider.vy = spider.y > player_rows ? -0.1f : 0.1f * (random_index(3) - 1);
                }
            }
        }
        if (!spider_active && uniform() < (easy ? 0.0f : 0.005f)) {
            const float y = random_index(player_rows) + 0.5f;
            const bool right = uniform() < 0.5f;
            spider = {right ? size - 0.5f : 0.5f, y, 0.75f, 0.75f / spiders[0].aspect,
                      right ? -0.1f : 0.1f, 0.1f};
            spider_birth = tick;
            spider_active = true;
        }
    }

    Transition step(int action) override {
        const int dx = action < 9 ? action / 3 - 1 : 0;
        const int dy = action < 9 ? action % 3 - 1 : 0;
        player.vx = 0.45f * (player.vx + dx);
        player.vy = 0.45f * (player.vy + dy);
        move_player(dx, dy);

        Transition result;
        ++explosion_age;
        if (firing) {
            laser.advance();
            firing = !laser.outside(size);
        }
        update_and_discard(segments, [&](Segment& segment) {
            move_segment(segment);
            const Body& body = segment.body;
            if (firing && laser.overlaps(body, -0.2f)) {
                firing = false;
                const int x = int(std::round(body.x - 0.5f));
                const int y = int(std::round(body.y - 0.5f));
                if (!Game::solid(x, y))
                    health[y * dimension + x] = 4;
                result.reward += 1;
                return true;
            }
            if (body.y <= -0.5f || player.overlaps(body))
                result.terminal = true;
            return false;
        });
        update_spider(result);
        if (firing)
            damage_mushrooms();
        if (!firing && action >= 9 && tick - last_fire > 5) {
            last_fire = tick;
            laser = {player.x, player.y + player.ry, 0.25f, 0.25f / lasers[0].aspect, 0, 1};
            firing = true;
        }
        if (segments.empty()) {
            result.reward += 12;
            result.terminal = true;
        }
        return result;
    }

    void draw(const Canvas& canvas) const override {
        canvas.background(desert, background_offset);
        for (int y = 0; y < dimension; ++y) {
            for (int x = 0; x < dimension; ++x) {
                const int hits = health[y * dimension + x];
                if (hits)
                    canvas.draw(mushrooms[4 - hits], {x + 0.5f, y + 0.5f, 0.5f, 0.5f});
            }
        }
        for (const auto& segment : segments) {
            const Body& body = segment.body;
            canvas.draw(bugs[tick % 2], body, body.vy < 0 ? 0 : -segment.direction * pi / 2);
        }
        if (spider_active)
            canvas.draw(spiders[(tick - spider_birth) % 2], spider);
        if (explosion_age < 5)
            canvas.draw(explosions[explosion_age], explosion);
        if (firing)
            canvas.draw(lasers[(tick - last_fire) % 2], laser);
        canvas.draw(ships[tick % 2], player);
    }
};

} // namespace

std::unique_ptr<Game> make_game() { return std::make_unique<Caterpillar>(); }

} // namespace contest
