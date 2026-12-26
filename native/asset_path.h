#pragma once

#include "../cenv/cenv.h"

#include <string>

// Included once by each game's texture loader. Each private library instance
// owns a copy of the prefix, even when multiple games run on the same thread.
static std::string asset_prefix;

extern "C" CENV_API void cenv_set_asset_root(const char* root) {
    asset_prefix = std::string(root) + "/";
}
