#include "common_assets.h"
#include "../../native/asset_path.h"

void Asset_Texture::load(const std::string &name) {
    SDL_Surface* surface = IMG_Load((asset_prefix + name).c_str());

    if (surface == nullptr)
        throw std::runtime_error("Could not load surface \"" + name + "\"!");

    width = surface->w;
    height = surface->h;

    window_texture = SDL_CreateTextureFromSurface(gr.window_renderer, surface);
    obs_texture = SDL_CreateTextureFromSurface(gr.obs_renderer, surface);

    SDL_DestroySurface(surface);
}

Asset_Texture::~Asset_Texture() {
    clear();
}

void Asset_Texture::clear() {
    if (window_texture != nullptr)
        SDL_DestroyTexture(window_texture);

    if (obs_texture != nullptr)
        SDL_DestroyTexture(obs_texture);

    window_texture = nullptr;
    obs_texture = nullptr;
    width = height = 0;
}

Asset_Manager<Asset_Texture> manager_texture;
