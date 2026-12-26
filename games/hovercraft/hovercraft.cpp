// Adapted from OpenAI Procgen, contest-envs, games/hovercraft.cpp (MIT).
#include "../../native/contest.h"

namespace contest {
namespace {

enum class Kind { Wall, Blade, Heart, Finish };

struct Obstacle {
    Body body;
    Kind kind;
    int theme = 0;
};

struct Trail {
    Body body;
    int age = 0;
};

class Hovercraft : public Game {
    Sprite ships[5] = {"hovercraft/shipBeige_manned.png", "hovercraft/shipBlue_manned.png",
                       "hovercraft/shipGreen_manned.png", "hovercraft/shipPink_manned.png",
                       "hovercraft/shipYellow_manned.png"};
    Sprite blades[3] = {"hovercraft/blade_1.png", "hovercraft/blade_2.png", "hovercraft/blade_3.png"};
    Sprite walls[3] = {"misc_assets/tile_bricksGrey.png", "misc_assets/tile_bricksGrown.png",
                       "misc_assets/tile_bricksRed.png"};
    Sprite heart{"hovercraft/tilePink_24.png"};
    Sprite smoke{"misc_assets/iconCircle_white.png"};
    Sprite skies[10] = {"platform_backgrounds/battleback1.png", "platform_backgrounds/battleback2.png",
                        "platform_backgrounds/battleback3.png", "platform_backgrounds/battleback4.png",
                        "platform_backgrounds/battleback5.png", "platform_backgrounds/battleback6.png",
                        "platform_backgrounds/battleback7.png", "platform_backgrounds/battleback8.png",
                        "platform_backgrounds/battleback9.png", "platform_backgrounds/battleback10.png"};

    std::vector<Obstacle> obstacles;
    std::vector<Trail> trails;
    float lift, gravity, speed;
    int ship, brick, interval, wall_timer;

    void reset() override {
        start_level(20, 10);
        player = {1, 10, 0.65f, 0.65f};
        ship = random_index(5);
        brick = random_index(3);
        if (easy) {
            ship = 1;
            brick = 2;
            background = 0;
            background_offset = 0;
        }
        lift = easy ? 0.25f : 0.5f;
        gravity = easy ? -0.1f : -0.2f;
        speed = easy ? 0.125f : 0.25f;
        interval = easy ? 10 : 5;
        wall_timer = 0;
        obstacles.clear();
        trails.clear();
    }

    bool occupied(const Body &candidate, float margin = 0) const {
        if (candidate.overlaps(player, margin))
            return true;
        for (const auto &item : obstacles)
            if (candidate.overlaps(item.body, margin))
                return true;
        for (const auto &trail : trails)
            if (candidate.overlaps(trail.body, margin))
                return true;
        return false;
    }

    void spawn() {
        // The finish heart is followed by a full-height wall.
        if (tick >= 500) {
            if (tick == 500 + 2 * interval)
                obstacles.push_back({{size + 2, size / 2, 2, 2 / heart.aspect, -speed}, Kind::Finish});
            if (tick == 500 + 6 * interval)
                obstacles.push_back({{size + 0.5f, size / 2, 0.5f, size / 2, -speed}, Kind::Wall});
            return;
        }

        if (wall_timer == 0) {
            const float radius = 3 + random_index(4);
            Body wall{size + 0.5f, radius + uniform() * (size - 2 * radius), 0.5f, radius, -speed};
            if (occupied(wall)) {
                wall_timer = 3;
            } else {
                obstacles.push_back({wall, Kind::Wall});
                wall_timer = (3 + random_index(7)) * interval;
            }
        } else {
            --wall_timer;
        }

        if (tick % (2 * interval) == 0) {
            const bool bonus = random_index(3) == 1;
            const float r = bonus ? 0.65f : 1;
            Body body{size, 1 + uniform() * (size - 2), r, r, -speed};
            if (!occupied(body, bonus ? 0 : 2)) {
                const int theme = random_index(bonus ? 1 : 3);
                body.ry = r / (bonus ? heart.aspect : blades[theme].aspect);
                obstacles.push_back({body, bonus ? Kind::Heart : Kind::Blade, theme});
            }
        }
    }

    Transition step(int action) override {
        if (action >= 9)
            action = 4;
        const int dx = action / 3 - 1, dy = action % 3 - 1;
        player.vx = player.vx * 0.5f + dx * 0.25f;
        if (dy > 0)
            player.vy = std::min(2.0f, player.vy + lift);
        move_player(dx, dy);
        player.vy += gravity;

        Transition result{0.005f, player.y < player.ry + 0.1f || player.y > size - player.ry - 0.1f};
        update_and_discard(obstacles, [&](Obstacle &item) {
            item.body.advance();
            if (item.body.overlaps(player)) {
                if (item.kind == Kind::Heart) {
                    result.reward += 1;
                    return true;
                }
                if (item.kind == Kind::Finish)
                    result.reward += 10;
                result.terminal = true;
            }
            return item.body.outside(size);
        });
        update_and_discard(trails, [](Trail &trail) {
            trail.body.advance();
            trail.body.rx *= 1.05f;
            trail.body.ry *= 1.05f;
            return ++trail.age > 8;
        });
        spawn();
        trails.push_back({{player.x, player.y - player.ry / 2, 0.3f, 0.2f, 0, 0.01f}});
        return result;
    }

    void draw(const Canvas &canvas) const override {
        const float tile = size * 3;
        // Vary the starting scenery even when two seeds pick the same ship and sky.
        const float left = -std::fmod(background_offset * tile + tick * speed, tile);
        for (int i = 0; left + i * tile < size; ++i) {
            const float x = left + i * tile;
            canvas.draw(skies[background], {x + tile / 2, size / 2, tile / 2, tile / 2});
        }
        for (const auto &item : obstacles) {
            const Body &body = item.body;
            if (item.kind == Kind::Wall) {
                for (int i = 0; i < int(2 * body.ry); ++i)
                    canvas.draw(walls[brick], {body.x, body.y - body.ry + i + 0.5f, 0.5f, 0.5f});
            } else if (item.kind == Kind::Blade) {
                const float angle = -pi * (tick % 2) / (item.theme == 1 ? 1 : 8);
                canvas.draw(blades[item.theme], body, angle);
            } else {
                canvas.draw(heart, body);
            }
        }
        for (const auto &trail : trails)
            canvas.draw(smoke, trail.body, 0, false, 0.5f * std::pow(0.8f, float(trail.age)));
        canvas.draw(ships[ship], player);
    }
};
} // namespace

std::unique_ptr<Game> make_game() { return std::make_unique<Hovercraft>(); }
} // namespace contest
