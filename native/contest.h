#pragma once

#include <SDL3/SDL.h>
#include <algorithm>
#include <cmath>
#include <memory>
#include <random>
#include <vector>

// Shared parts of OpenAI Procgen's contest environments, adapted to CEnv.
// Each game is built as a separate library with its own state and renderers.
namespace contest {

constexpr float pi = 3.14159265358979323846f;

struct Body {
    float x, y, rx, ry;
    float vx = 0, vy = 0;

    bool overlaps(const Body& other, float margin = 0) const {
        return std::abs(x - other.x) < rx + other.rx + margin &&
               std::abs(y - other.y) < ry + other.ry + margin;
    }

    bool outside(float size) const {
        return x + rx < 0 || x - rx > size || y + ry < 0 || y - ry > size;
    }

    void advance() {
        x += vx;
        y += vy;
    }
};

template<class T, class Predicate>
void update_and_discard(std::vector<T>& items, Predicate remove) {
    auto next = items.begin();
    for (auto it = items.begin(); it != items.end(); ++it) {
        if (!remove(*it)) {
            if (next != it)
                *next = std::move(*it);
            ++next;
        }
    }
    items.erase(next, items.end());
}

struct Sprite {
    using Texture = std::unique_ptr<SDL_Texture, decltype(&SDL_DestroyTexture)>;
    Texture observation{nullptr, SDL_DestroyTexture};
    Texture frame{nullptr, SDL_DestroyTexture};
    float aspect;

    Sprite(const char* path);
};

// World coordinates start at the lower left. Angles are clockwise in radians.
struct Canvas {
    SDL_Renderer* renderer;
    bool is_observation;
    float size, width, height;

    void draw(const Sprite& sprite, const Body& body, float angle = 0,
              bool flip = false, float alpha = 1) const;
    void background(const Sprite& sprite, float offset) const;
};

struct Transition {
    float reward = 0;
    bool terminal = false;
};

class Game {
public:
    virtual ~Game() = default;
    virtual void reset() = 0;
    virtual Transition step(int action) = 0;
    virtual void draw(const Canvas& canvas) const = 0;

    std::mt19937 rng;
    int tick = 0;
    bool easy = false;
    float size = 20;
    int step_random = 0;

protected:
    Body player{};
    int background = 0;
    float background_offset = 0;

    // Use the contest generator's integer and float sampling on every platform.
    int random_index(int count) { return static_cast<int>(rng() % count); }
    float uniform() { return static_cast<float>(rng() / 4294967296.0); }
    void start_level(float dimension, int backgrounds);
    void move_player(float dx, float dy);
    virtual bool solid(int x, int y) const {
        return x < 0 || x >= size || y < 0 || y >= size;
    }
};

// Each native target supplies its own factory.
std::unique_ptr<Game> make_game();

} // namespace contest
