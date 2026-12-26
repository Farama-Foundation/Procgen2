#pragma once

#include "../cenv/cenv.h"

#include <cstring>

// Exploration uses a fixed hard-mode seed selected by the Python wrapper.
enum { DIST_EASY = 0, DIST_HARD = 1, DIST_EXTREME = 2, DIST_MEMORY = 10 };

inline int parse_distribution_mode(const cenv_option* options, int32_t count, int fallback) {
    for (int i = 0; i < count; ++i) {
        const auto& option = options[i];
        if (option.name && std::strcmp(option.name, "distribution_mode") == 0 &&
            option.value_type == CENV_VALUE_TYPE_INT)
            return option.value.i;
    }
    return fallback;
}
