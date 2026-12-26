// Adapted from OpenAI Procgen, contest-envs, games/safezone.cpp (MIT).
#include "../../native/contest.h"

namespace contest {
namespace {

constexpr int period = 75;
constexpr int spawn_time = 10;
constexpr int stop_time = 20;
constexpr int fire_time = 40;
constexpr int target = 5;

struct TimedBody {
    Body body;
    int age = 0;
    float angle = 0;
};

class SafeZone : public Game {
    Sprite ship{"misc_assets/playerShip1_blue.png"};
    Sprite exhaust{"misc_assets/towerDefense_tile295.png"};
    Sprite goal{"safezone/tileGreen_21.png"};
    Sprite turret{"safezone/spaceBuilding_011.png"};
    Sprite fire[6] = {"safezone/fire1.png", "safezone/fire2.png", "safezone/fire3.png",
                      "safezone/fire4.png", "safezone/fire5.png", "safezone/fire6.png"};
    Sprite skies[13] = {"space_backgrounds/deep_space_01.png",
                        "space_backgrounds/spacegen_01.png",
                        "space_backgrounds/milky_way_01.png",
                        "space_backgrounds/ez_space_lite_01.png",
                        "space_backgrounds/meyespace_v1_01.png",
                        "space_backgrounds/eye_nebula_01.png",
                        "space_backgrounds/deep_sky_01.png",
                        "space_backgrounds/space_nebula_01.png",
                        "space_backgrounds/Background-1.png",
                        "space_backgrounds/Background-2.png",
                        "space_backgrounds/Background-3.png",
                        "space_backgrounds/Background-4.png",
                        "space_backgrounds/parallax-space-backgound.png"};

    std::vector<TimedBody> turrets, goals, shots, trails;
    float rotation, angular_speed, turret_radius, goal_radius, fire_speed;
    int collected;

    Body marker(int i) const { return {size - 0.5f - 0.8f * i, size - 0.5f, 0.3f, 0.3f}; }

    bool occupied(const Body &candidate) const {
        for (int i = 0; i < target; ++i)
            if (candidate.overlaps(marker(i)))
                return true;
        for (const auto* group : {&turrets, &goals, &shots, &trails})
            for (const auto &item : *group)
                if (candidate.overlaps(item.body))
                    return true;
        return false;
    }

    Body spawn_position(float radius, bool avoid_player) {
        Body body{0, 0, radius, radius};
        for (int i = 0; i < 100; ++i) {
            body.x = radius + (size - 2 * radius) * uniform();
            body.y = radius + (size - 2 * radius) * uniform();
            if (!occupied(body) && (!avoid_player || !body.overlaps(player)))
                break;
        }
        return body;
    }

    void reset() override {
        start_level(easy ? 20 : 25, 13);
        collected = 0;
        rotation = angular_speed = 0;
        turret_radius = easy ? 1 : 0.5f;
        goal_radius = easy ? 1.5f : 1;
        fire_speed = easy ? 1 : 3;
        turrets.clear();
        shots.clear();
        trails.clear();
        goals.clear();
        player = spawn_position(easy ? 1 : 0.75f, false);
    }

    void wave() {
        // Three distinct starting lanes. Safe strips may overlap.
        const float spacing = 2 * turret_radius;
        const int lanes = int(size / spacing);
        const int gap = easy ? 2 : 5;
        std::vector<bool> starts(lanes), safe(lanes);
        for (int i = 0; i < 3; ++i) {
            int first;
            do {
                first = random_index(lanes - gap + 1);
            } while (starts[first]);
            starts[first] = true;
            for (int j = first; j < first + gap; ++j)
                safe[j] = true;
        }

        const bool horizontal = random_index(2) == 1;
        const bool reflected = random_index(2) == 1;
        const float angle = (horizontal ? 0 : pi / 2) + (reflected ? pi : 0);
        const float start = reflected ? size + turret_radius : -turret_radius;
        const float speed = (reflected ? -spacing : spacing) / (stop_time - spawn_time);
        for (int i = 0; i < lanes; ++i) {
            if (safe[i])
                continue;
            const float lane = (i + 0.5f) * spacing;
            Body body{horizontal ? start : lane, horizontal ? lane : start, turret_radius, turret_radius,
                      horizontal ? speed : 0,    horizontal ? 0 : speed};
            turrets.push_back({body, 0, angle});
        }
        goals.push_back({spawn_position(goal_radius, true)});
    }

    void shoot(const TimedBody &source) {
        const float dx = std::cos(source.angle), dy = std::sin(source.angle);
        const float offset = 1.5f + (tick % 6) / 3.0f;
        const bool horizontal = std::abs(dx) > 0.5f;
        shots.push_back({{source.body.x + dx * offset, source.body.y + dy * offset, horizontal ? 1.0f : 0.2f,
                          horizontal ? 0.2f : 1.0f, fire_speed * dx, fire_speed * dy},
                         0,
                         pi - source.angle});
    }

    void steer(int action) {
        if (action >= 9)
            action = 4;
        const float theta = pi / 2 - rotation;
        float acceleration = float(action % 3 - 1);
        if (acceleration < 0)
            acceleration *= 0.33f;
        if (acceleration > 0) {
            const float r = player.rx;
            trails.push_back(
                {{player.x - r * std::cos(theta), player.y - r * std::sin(theta), r / 2, r / 2}, 0, -theta - pi / 2});
        }
        const float dx = acceleration * std::cos(theta), dy = acceleration * std::sin(theta);
        player.vx = 0.9f * (player.vx + 0.09f * dx);
        player.vy = 0.9f * (player.vy + 0.09f * dy);
        const int turn = action / 3 - 1;
        angular_speed = 0.5f * (angular_speed + turn * pi / 12);
        move_player(dx, dy);
        rotation += angular_speed;
    }

    Transition step(int action) override {
        steer(action);
        Transition result;
        update_and_discard(trails, [&](TimedBody &item) {
            item.body.rx *= 1.25f;
            item.body.ry *= 1.25f;
            return ++item.age > 4 || item.body.outside(size);
        });
        update_and_discard(turrets, [&](TimedBody &item) {
            item.body.advance();
            if (player.overlaps(item.body))
                result.terminal = true;
            return ++item.age > 50;
        });
        update_and_discard(shots, [&](TimedBody &shot) {
            shot.body.advance();
            if (player.overlaps(shot.body))
                result.terminal = true;
            return shot.body.outside(size);
        });
        update_and_discard(goals, [&](TimedBody &item) {
            if (player.overlaps(item.body)) {
                result.reward += 1;
                if (++collected == target) {
                    result.reward += 5;
                    result.terminal = true;
                }
                return true;
            }
            return ++item.age > 100;
        });

        const int phase = tick % period;
        if (phase == spawn_time) {
            wave();
        } else if (phase >= fire_time) {
            for (const auto &item : turrets)
                shoot(item);
        } else if (phase >= stop_time) {
            for (auto &item : turrets)
                item.body.vx = item.body.vy = 0;
        }
        for (auto &item : goals)
            item.body.rx = item.body.ry = goal_radius * (1 + 0.1f * std::cos(float(tick)));
        return result;
    }

    void draw(const Canvas &canvas) const override {
        canvas.background(skies[background], background_offset);
        for (const auto &item : turrets)
            canvas.draw(turret, item.body, pi / 2 - item.angle);
        for (const auto &item : goals)
            canvas.draw(goal, item.body);
        for (const auto &item : shots) {
            Body body = item.body;
            if (body.ry > body.rx)
                std::swap(body.rx, body.ry);
            canvas.draw(fire[tick % 6], body, item.angle);
        }
        for (const auto &item : trails)
            canvas.draw(exhaust, item.body, item.angle, false, std::pow(0.8f, float(item.age)));
        canvas.draw(ship, player, rotation);
        for (int i = 0; i < collected; ++i)
            canvas.draw(goal, marker(i));
    }
};
} // namespace

std::unique_ptr<Game> make_game() { return std::make_unique<SafeZone>(); }
} // namespace contest
