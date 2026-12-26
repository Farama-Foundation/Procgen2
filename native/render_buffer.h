#pragma once

#include "../cenv/cenv.h"

#include <SDL3/SDL.h>
#include <climits>
#include <cstdlib>
#include <cstring>

// One per game library. Observations and full-size frames always use the same
// RGBA byte order, regardless of the desktop's pixel format or row pitch.
class RenderTargets {
    SDL_Surface* frame = nullptr;
    SDL_Surface* observation = nullptr;
    SDL_Window* window = nullptr;
    Uint64 next_frame = 0;
    bool dismissed = false;

    // SDL shuts down *all* software renderers on the last video quit. Private
    // game libraries may share SDL, so keep our video reference until the last
    // target closes, including targets created before the first human window.
    static bool retain_targets(bool human) {
        const auto props = SDL_GetGlobalProperties();
        if (!SDL_LockProperties(props))
            return false;
        if (human && !SDL_GetBooleanProperty(props, "procgen2.video", false)) {
            if (!SDL_InitSubSystem(SDL_INIT_VIDEO)) {
                SDL_UnlockProperties(props);
                return false;
            }
            SDL_SetBooleanProperty(props, "procgen2.video", true);
        }
        const auto count = SDL_GetNumberProperty(props, "procgen2.targets", 0);
        SDL_SetNumberProperty(props, "procgen2.targets", count + 1);
        SDL_UnlockProperties(props);
        return true;
    }

    static void release_targets() {
        const auto props = SDL_GetGlobalProperties();
        SDL_LockProperties(props);
        const auto count = SDL_GetNumberProperty(props, "procgen2.targets", 0) - 1;
        SDL_SetNumberProperty(props, "procgen2.targets", count);
        if (count == 0 && SDL_GetBooleanProperty(props, "procgen2.video", false)) {
            SDL_ClearProperty(props, "procgen2.video");
            SDL_QuitSubSystem(SDL_INIT_VIDEO);
        }
        SDL_UnlockProperties(props);
    }

    static int copy_rgb(SDL_Surface* src, uint8_t* dst) {
        return SDL_ConvertPixels(src->w, src->h, src->format, src->pixels, src->pitch, SDL_PIXELFORMAT_RGB24, dst,
                                 src->w * 3)
                   ? 0
                   : -1;
    }

    static bool SDLCALL filter_events(void* context, SDL_Event* event) {
        auto &targets = *static_cast<RenderTargets*>(context);
        // Leave events for other windows in the shared SDL queue.
        if (SDL_GetWindowFromEvent(event) != targets.window)
            return true;
        if (event->type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
            targets.dismissed = true;
        return false;
    }

public:
    SDL_Renderer* frame_renderer = nullptr;
    SDL_Renderer* obs_renderer = nullptr;

    bool open(const char* title, const char* mode, int width, int height, int obs_width, int obs_height,
              cenv_render_data &data) {
        if (width <= 0 || height <= 0 || width > INT_MAX / 4 / height)
            return false;

        // Software surfaces don't need a video driver. In particular, never
        // force a global offscreen driver on a later human environment.
        const bool human = mode && std::strcmp(mode, "human") == 0;
        if (!retain_targets(human))
            return false;
        if (human) {
            window = SDL_CreateWindow(title, width, height, 0);
            if (!window) {
                release_targets();
                return false;
            }
        } else {
            data.value_buffer.b = static_cast<uint8_t*>(std::malloc(size_t(width) * height * 3));
            if (!data.value_buffer.b) {
                release_targets();
                return false;
            }
        }

        frame = SDL_CreateSurface(width, height, SDL_PIXELFORMAT_RGBA32);
        observation = SDL_CreateSurface(obs_width, obs_height, SDL_PIXELFORMAT_RGBA32);
        if (frame)
            frame_renderer = SDL_CreateSoftwareRenderer(frame);
        if (observation)
            obs_renderer = SDL_CreateSoftwareRenderer(observation);
        if (!frame_renderer || !obs_renderer) {
            close(data);
            return false;
        }

        data.value_type = CENV_VALUE_TYPE_BYTE;
        data.value_buffer_width = width;
        data.value_buffer_height = height;
        data.value_buffer_channels = 3;
        return true;
    }

    int read_observation(uint8_t* dst) const { return copy_rgb(observation, dst); }

    int present(uint8_t* dst) {
        if (!window)
            return copy_rgb(frame, dst);

        SDL_PumpEvents();
        SDL_FilterEvents(filter_events, this);
        if (dismissed) {
            SDL_HideWindow(window);
            return 0;
        }

        // Reacquire the window-owned surface after any display changes.
        SDL_Surface* screen = SDL_GetWindowSurface(window);
        if (!screen || !SDL_BlitSurfaceScaled(frame, nullptr, screen, nullptr, SDL_SCALEMODE_NEAREST))
            return -1;

        const Uint64 now = SDL_GetTicksNS();
        if (now < next_frame)
            SDL_DelayNS(next_frame - now);
        if (!SDL_UpdateWindowSurface(window))
            return -1;
        next_frame = SDL_GetTicksNS() + SDL_NS_PER_SECOND / 15;
        return 0;
    }

    void close(cenv_render_data &data) {
        if (frame_renderer)
            SDL_DestroyRenderer(frame_renderer);
        if (obs_renderer)
            SDL_DestroyRenderer(obs_renderer);
        SDL_DestroySurface(frame);
        SDL_DestroySurface(observation);
        if (window)
            SDL_DestroyWindow(window);
        release_targets();
        std::free(data.value_buffer.b);
        data = {};
        *this = RenderTargets{};
    }
};
