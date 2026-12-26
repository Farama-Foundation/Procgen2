// Adapted from OpenAI Procgen, contest-envs, games/gemjourney.cpp (MIT).
#include "../../native/contest.h"

namespace contest {
namespace {

struct Gem {
    Body body;
    int frame;
};

struct Bird {
    Body body;
    bool shooter;
    int born;
    bool hit = false;
};

struct Effect {
    Body body;
    int age;
    const Sprite* sprite;
};

struct Projectile {
    Body body;
    int frame = 0;
};

class GemJourney : public Game {
    Sprite pig{"gemjourney/pig.png"};
    Sprite mine{"gemjourney/croc.png"};
    Sprite house{"gemjourney/house.png"};
    Sprite drone{"gemjourney/chick.png"};
    Sprite shooter{"gemjourney/chicken.png"};
    Sprite gems[5] = {"gemjourney/gem-1.png", "gemjourney/gem-2.png", "gemjourney/gem-3.png",
                      "gemjourney/gem-4.png", "gemjourney/gem-5.png"};
    Sprite foxes[6] = {"gemjourney/fox-run-1.png", "gemjourney/fox-run-2.png",
                       "gemjourney/fox-run-3.png", "gemjourney/fox-run-4.png",
                       "gemjourney/fox-run-5.png", "gemjourney/fox-run-6.png"};
    Sprite worms[2] = {"kenney/Enemies/wormGreen.png", "kenney/Enemies/wormGreen_move.png"};
    Sprite scenery[2] = {"gemjourney/background1.png", "gemjourney/background2.png"};

    Body houses[2];
    std::vector<Gem> crystals;
    std::vector<Body> mines;
    std::vector<Bird> birds;
    std::vector<Projectile> friendly, hostile;
    std::vector<Effect> trails, fading;
    int last_fire;
    float spawn_probability;

    bool touches_mine(const Body& body) const {
        for (const auto& obstacle : mines)
            if (body.overlaps(obstacle))
                return true;
        return false;
    }

    bool occupied(const Body& body) const {
        if (body.overlaps(player) || body.overlaps(houses[0]) ||
            body.overlaps(houses[1]) || touches_mine(body))
            return true;
        for (const auto& gem : crystals)
            if (body.overlaps(gem.body))
                return true;
        return false;
    }

    Body place() {
        Body body{0, 0, 0.5f, 0.5f};
        for (int i = 0; i <= 100; ++i) {
            body.x = 0.5f + uniform() * (size - 1);
            body.y = 0.5f + uniform() * (size - 1);
            if (!occupied(body))
                break;
        }
        return body;
    }

    void reset() override {
        start_level(easy ? 12 : 20, 2);
        spawn_probability = 0.005f + 0.025f * uniform();
        player = {size / 2, size / 2, 0.5f, 0.5f / pig.aspect};
        last_fire = 0;
        crystals.clear();
        mines.clear();
        birds.clear();
        friendly.clear();
        hostile.clear();
        trails.clear();
        fading.clear();

        // Preserve the source generator's theme draws, including single-frame sprites.
        for (int i = 0; i < 2; ++i) {
            houses[i] = {i == 0 ? 1 : size - 1, size / 2, 1, 1 / house.aspect};
            random_index(1);
        }
        for (int i = 0; i < (easy ? 6 : 10); ++i) {
            random_index(5);
            Body body = place();
            const int frame = random_index(5);
            body.ry = body.rx / gems[frame].aspect;
            crystals.push_back({body, frame});
        }
        const int count = random_index(easy ? 6 : 16);
        for (int i = 0; i < count; ++i) {
            Body body = place();
            random_index(1);
            body.ry = body.rx / mine.aspect;
            mines.push_back(body);
        }
    }

    void update_birds() {
        if (birds.size() < (easy ? 3u : 8u) && uniform() < spawn_probability) {
            const bool fires = uniform() < 0.3f;
            const float x = random_index(2) == 0 ? 0.5f : size - 0.5f;
            random_index(1);
            const Sprite& sprite = fires ? shooter : drone;
            birds.push_back({{x, size / 2, 0.5f, 0.5f / sprite.aspect}, fires, tick});
        }
        for (auto& bird : birds) {
            Body& body = bird.body;
            if ((tick - bird.born) % 10 == 0) {
                body.vx += uniform() - 0.5f;
                body.vy += uniform() - 0.5f;
                const float speed = std::hypot(body.vx, body.vy);
                if (speed > 0.2f) {
                    body.vx *= 0.2f / speed;
                    body.vy *= 0.2f / speed;
                }
                if (body.x + body.vx < 0)
                    body.vx = std::abs(body.vx);
                if (body.x + body.vx > size)
                    body.vx = -std::abs(body.vx);
                if (body.y + body.vy < 0)
                    body.vy = std::abs(body.vy);
                if (body.y + body.vy > size)
                    body.vy = -std::abs(body.vy);
            }
            if (bird.shooter && uniform() < 0.05f) {
                const float angle = uniform() * 2 * pi;
                hostile.push_back({{body.x, body.y, 0.5f, 0.5f,
                                    0.3f * std::cos(angle), 0.3f * std::sin(angle)}});
            }
        }
    }

    void fire() {
        const float speed = std::hypot(player.vx, player.vy);
        if (speed <= 0.005f || friendly.size() >= 5 || tick - last_fire <= 4)
            return;
        last_fire = tick;
        const float dx = player.vx / speed, dy = player.vy / speed;
        friendly.push_back({{player.x + player.rx * dx, player.y + player.ry * dy, 0.75f, 0.75f,
                             player.vx + 0.3f * dx, player.vy + 0.3f * dy}});
    }

    Transition step(int action) override {
        const bool shooting = action >= 9;
        const int dx = shooting ? 0 : action / 3 - 1, dy = shooting ? 0 : action % 3 - 1;
        player.vx = 0.97f * (player.vx + dx * 0.05f);
        player.vy = 0.97f * (player.vy + dy * 0.05f);
        move_player(dx, dy);

        Transition result;
        result.terminal = touches_mine(player) || player.overlaps(houses[0]) || player.overlaps(houses[1]);
        update_and_discard(crystals, [&](Gem& gem) {
            gem.frame = (gem.frame + 1) % 5;
            if (!gem.body.overlaps(player))
                return false;
            result.reward += 1;
            return true;
        });
        if (crystals.empty()) {
            result.terminal = true;
            result.reward += 10;
        }

        update_and_discard(fading, [](Effect& effect) {
            effect.body.rx /= 1.2f;
            effect.body.ry /= 1.2f;
            return ++effect.age > 4;
        });
        for (auto& bird : birds)
            bird.body.advance();
        update_and_discard(friendly, [&](Projectile& shot) {
            shot.body.advance();
            shot.frame = (shot.frame + 1) % 6;
            for (auto it = birds.rbegin(); it != birds.rend(); ++it) {
                if (!it->hit && shot.body.overlaps(it->body)) {
                    it->hit = true;
                    fading.push_back({it->body, 0, it->shooter ? &shooter : &drone});
                    return true;
                }
            }
            return shot.body.outside(size) || touches_mine(shot.body);
        });
        update_and_discard(birds, [&](const Bird& bird) {
            if (!bird.hit && player.overlaps(bird.body))
                result.terminal = true;
            return bird.hit;
        });
        update_and_discard(hostile, [&](Projectile& shot) {
            shot.body.advance();
            shot.frame = 1 - shot.frame;
            if (shot.body.overlaps(player))
                result.terminal = true;
            return shot.body.outside(size) || touches_mine(shot.body);
        });
        update_and_discard(trails, [](Effect& effect) { return ++effect.age > 5; });
        trails.push_back({player, 0, &pig});
        update_birds();
        if (shooting)
            fire();
        return result;
    }

    void draw(const Canvas& canvas) const override {
        canvas.background(scenery[background], background_offset);
        canvas.draw(house, houses[0], 0, true);
        canvas.draw(house, houses[1]);
        for (const auto& gem : crystals)
            canvas.draw(gems[gem.frame], gem.body);
        for (const auto& body : mines)
            canvas.draw(mine, body);
        for (const auto& bird : birds)
            canvas.draw(bird.shooter ? shooter : drone, bird.body);
        for (const auto& shot : friendly)
            canvas.draw(foxes[shot.frame], shot.body, 0, shot.body.vx < 0);
        for (const auto& shot : hostile)
            canvas.draw(worms[shot.frame], shot.body, 0, shot.body.vx > 0);
        for (const auto& effect : fading)
            canvas.draw(*effect.sprite, effect.body, effect.age * pi / 0.3f, false,
                        std::pow(0.9f, float(effect.age)));
        for (const auto& effect : trails)
            canvas.draw(pig, effect.body, 0, false, std::pow(0.5f, float(effect.age)));
        canvas.draw(pig, player);
    }
};
} // namespace

std::unique_ptr<Game> make_game() { return std::make_unique<GemJourney>(); }
} // namespace contest
