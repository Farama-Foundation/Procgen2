# CEnv loads a private copy of each library from a temporary directory. Link
# SDL statically so these copies never need a relative path back to the wheel.
cmake_policy(SET CMP0135 NEW)
include(FetchContent)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(BUILD_SHARED_LIBS OFF)
set(SDL_SHARED OFF)
set(SDL_STATIC ON)
set(SDL_TEST_LIBRARY OFF)

# Games use software rendering to memory surfaces, with no desktop or audio.
set(SDL_UNIX_CONSOLE_BUILD ON)
foreach(feature IN ITEMS COCOA X11 WAYLAND KMSDRM OPENGL OPENGLES VULKAN GPU METAL
                         RENDER_METAL AUDIO CAMERA JOYSTICK HAPTIC HIDAPI SENSOR TRAY)
    set(SDL_${feature} OFF)
endforeach()

# Use SDL_image's built-in PNG decoder and avoid optional host codecs.
set(SDLIMAGE_BACKEND_IMAGEIO OFF)
set(SDLIMAGE_PNG_LIBPNG OFF)
set(SDLIMAGE_PNG_SAVE OFF)
foreach(format IN ITEMS ANI AVIF BMP GIF JPG JXL LBM PCX PNM QOI SVG TGA TIF WEBP XCF XPM XV)
    set(SDLIMAGE_${format} OFF)
endforeach()

FetchContent_Declare(SDL3
    URL https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-3.4.22.tar.gz
    URL_HASH SHA256=60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427
    OVERRIDE_FIND_PACKAGE)
FetchContent_Declare(SDL3_image
    URL https://github.com/libsdl-org/SDL_image/releases/download/release-3.4.10/SDL3_image-3.4.10.tar.gz
    URL_HASH SHA256=081f583c499b34e0b573d84b7e13cdb6f74328eb35510e1a38504f22a20f7ebb
    OVERRIDE_FIND_PACKAGE)
FetchContent_MakeAvailable(SDL3 SDL3_image)

install(FILES "${sdl3_SOURCE_DIR}/LICENSE.txt" DESTINATION procgen2/licenses RENAME SDL3.txt)
install(FILES "${sdl3_image_SOURCE_DIR}/LICENSE.txt" DESTINATION procgen2/licenses RENAME SDL3_image.txt)
