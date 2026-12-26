#include "contest.h"
#include "asset_path.h"
#include "distribution_mode.h"
#include "render_buffer.h"

#include <SDL3_image/SDL_image.h>
#include <ctime>
#include <stdexcept>

cenv_make_data make_data{};
cenv_reset_data reset_data{};
cenv_step_data step_data{};
cenv_render_data render_data{};

namespace {
constexpr int obs_size = 64;
constexpr int timeout = 1000;
RenderTargets targets;
std::unique_ptr<contest::Game> game;

// CEnv borrows these fixed-size buffers for the lifetime of the library.
float bounds[] = {0, 255};
int32_t actions_count = 15;
uint8_t screen[obs_size * obs_size * 3];
cenv_key_value observation_space{}, action_space{}, observation{};

int option(cenv_option* options, int count, const char* key, int fallback) {
    for (int i = 0; i < count; ++i) {
        if (options[i].name && !std::strcmp(options[i].name, key) &&
            options[i].value_type == CENV_VALUE_TYPE_INT)
            return options[i].value.i;
    }
    return fallback;
}

int render(bool is_observation) {
    auto* renderer = is_observation ? targets.obs_renderer : targets.frame_renderer;
    const int width = is_observation ? obs_size : render_data.value_buffer_width;
    const int height = is_observation ? obs_size : render_data.value_buffer_height;
    SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255);
    SDL_RenderClear(renderer);
    game->draw({renderer, is_observation, game->size, float(width), float(height)});
    if (!SDL_FlushRenderer(renderer))
        return -1;
    return is_observation ? targets.read_observation(screen)
                          : targets.present(render_data.value_buffer.b);
}
} // namespace

namespace contest {
Sprite::Sprite(const char* path) {
    const std::string file = asset_prefix + "assets/" + path;
    std::unique_ptr<SDL_Surface, decltype(&SDL_DestroySurface)> image(
        IMG_Load(file.c_str()), SDL_DestroySurface);
    if (!image)
        throw std::runtime_error("Cannot load " + file);
    aspect = float(image->w) / image->h;
    observation.reset(SDL_CreateTextureFromSurface(targets.obs_renderer, image.get()));
    frame.reset(SDL_CreateTextureFromSurface(targets.frame_renderer, image.get()));
    if (!observation || !frame)
        throw std::runtime_error("Cannot create textures for " + file);
}

void Canvas::draw(const Sprite& sprite, const Body& body, float angle, bool flip, float alpha) const {
    const SDL_FRect rect{(body.x - body.rx) * width / size, (size - body.y - body.ry) * height / size,
                         2 * body.rx * width / size, 2 * body.ry * height / size};
    auto* texture = is_observation ? sprite.observation.get() : sprite.frame.get();
    SDL_SetTextureAlphaModFloat(texture, alpha);
    SDL_RenderTextureRotated(renderer, texture, nullptr, &rect, angle * 180 / pi,
                             nullptr, flip ? SDL_FLIP_HORIZONTAL : SDL_FLIP_NONE);
}

void Canvas::background(const Sprite& sprite, float offset) const {
    const float half_width = size * sprite.aspect / 2;
    draw(sprite, {half_width - offset * (2 * half_width - size), size / 2, half_width, size / 2});
}

void Game::start_level(float dimension, int backgrounds) {
    size = dimension;
    background_offset = uniform();
    background = random_index(backgrounds);
    player = {0.4f + uniform() * (size - 0.8f), 0.4f + uniform() * (size - 0.8f), 0.4f, 0.4f};
}

void Game::move_player(float dx, float dy) {
    // Split fast motion into quarter-tile steps and slide along blocked axes.
    const int steps = std::max(4, int(4 * std::hypot(player.vx, player.vy)));
    const float vx = player.vx / steps, vy = player.vy / steps;
    const bool horizontal_first = dy == 0 && (dx != 0 || std::abs(vx) > std::abs(vy) ||
        (std::abs(vx) == std::abs(vy) && step_random % 2 == 0));
    auto move = [&](bool horizontal) {
        float& position = horizontal ? player.x : player.y;
        const float radius = horizontal ? player.rx : player.ry;
        const float delta = horizontal ? vx : vy;
        position += delta;
        for (float sx : {-0.98f, 0.98f}) {
            for (float sy : {-0.98f, 0.98f}) {
                if (solid(int(std::floor(player.x + sx * player.rx)),
                          int(std::floor(player.y + sy * player.ry)))) {
                    position = delta > 0 ? std::floor(position + radius) - radius
                                         : std::ceil(position - radius) + radius;
                    return;
                }
            }
        }
        (horizontal ? player.vx : player.vy) += delta;
    };
    player.vx = player.vy = 0;
    for (int i = 0; i < steps; ++i) {
        move(horizontal_first);
        move(!horizontal_first);
    }
}
} // namespace contest

int32_t cenv_get_env_version() { return 100; }

int32_t cenv_make(const char* mode, cenv_option* options, int32_t count) {
    cenv_close();
    const int width = option(options, count, "width", 512);
    const int height = option(options, count, "height", 512);
    if (!targets.open(PROCGEN2_GAME_NAME, mode, width, height, obs_size, obs_size, render_data))
        return -1;
    try {
        game = contest::make_game();
        game->rng.seed(static_cast<unsigned>(std::time(nullptr)));
        observation_space = {"screen", CENV_SPACE_TYPE_BOX, 2, {}};
        observation_space.value_buffer.f = bounds;
        action_space = {"action", CENV_SPACE_TYPE_MULTI_DISCRETE, 1, {}};
        action_space.value_buffer.i = &actions_count;
        observation = {"screen", CENV_VALUE_TYPE_BYTE, int32_t(sizeof(screen)), {}};
        observation.value_buffer.b = screen;
        make_data = {1, &observation_space, 1, &action_space};
        reset_data = {1, &observation, 0, nullptr};
        step_data.observations_size = 1;
        step_data.observations = &observation;
        if (cenv_reset(options, count) == 0)
            return 0;
    } catch (const std::exception& error) {
        SDL_Log("%s", error.what());
    }
    cenv_close();
    return -1;
}

int32_t cenv_reset(cenv_option* options, int32_t count) {
    if (!game)
        return -1;
    for (int i = 0; i < count; ++i) {
        if (options[i].name && !std::strcmp(options[i].name, "seed") &&
            options[i].value_type == CENV_VALUE_TYPE_INT)
            game->rng.seed(options[i].value.i);
    }
    game->easy = parse_distribution_mode(options, count, game->easy ? DIST_EASY : DIST_HARD) == DIST_EASY;
    game->tick = 0;
    game->reset();
    return render(true);
}

int32_t cenv_step(cenv_key_value* actions, int32_t count) {
    if (!game || count != 1 || !actions || actions->value_type != CENV_VALUE_TYPE_INT ||
        actions->value_buffer_size != 1 || !actions->value_buffer.i)
        return -1;
    const int action = actions->value_buffer.i[0];
    if (action < 0 || action >= actions_count)
        return -1;

    ++game->tick;
    game->step_random = game->rng() % 1000000;
    const auto result = game->step(action);
    step_data.reward.f = result.reward;
    step_data.terminated = result.terminal;
    step_data.truncated = game->tick >= timeout;
    return render(true);
}

int32_t cenv_render() {
    return game ? render(false) : -1;
}

void cenv_close() {
    // Destroy game-owned textures while both software renderers are alive.
    game.reset();
    if (targets.frame_renderer)
        targets.close(render_data);
    make_data = {};
    reset_data = {};
    step_data = {};
}
