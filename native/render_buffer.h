#pragma once

#include <climits>
#include <cstddef>
#include <cstdint>
#include <cstdlib>

inline std::uint8_t* allocate_rgb_frame(int width, int height) {
    // The surface copy indexes four-byte SDL pixels with signed int offsets.
    if (width <= 0 || height <= 0 || width > INT_MAX / 4 / height)
        return nullptr;

    const std::size_t pixels = static_cast<std::size_t>(width) * height;
    return static_cast<std::uint8_t*>(std::malloc(pixels * 3));
}
