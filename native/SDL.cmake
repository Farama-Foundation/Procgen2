include(FetchContent)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(BUILD_SHARED_LIBS OFF)
set(SDL_TEST_LIBRARY OFF)

# A private copy of each game is loaded per environment. Cocoa classes must
# be registered only once in a process, so macOS games share one SDL dylib.
if(APPLE)
    set(SDL_SHARED ON)
    set(SDL_STATIC OFF)
    set(CMAKE_INSTALL_RPATH "@loader_path")
    # Cocoa presents software window surfaces through an accelerated renderer.
    set(SDL_METAL ON)
    set(SDL_RENDER_METAL ON)
else()
    set(SDL_SHARED OFF)
    set(SDL_STATIC ON)
endif()

# Keep desktop windows and the dummy driver for tests. Software rendering
# only needs core X11 and Xext on Linux. Headless source builds can omit X11.
set(SDL_UNIX_CONSOLE_BUILD ON)
foreach(feature IN ITEMS WAYLAND KMSDRM OPENGL OPENGLES VULKAN GPU
                         AUDIO CAMERA JOYSTICK HAPTIC HIDAPI SENSOR TRAY
                         X11_XCURSOR X11_XDBE X11_XINPUT X11_XFIXES X11_XRANDR
                         X11_XSCRNSAVER X11_XSHAPE X11_XSYNC X11_XTEST)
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

if(APPLE)
    install(TARGETS SDL3-shared LIBRARY DESTINATION procgen2/lib NAMELINK_SKIP)
endif()

install(FILES "${sdl3_SOURCE_DIR}/LICENSE.txt" DESTINATION procgen2/licenses RENAME SDL3.txt)
install(FILES "${sdl3_image_SOURCE_DIR}/LICENSE.txt" DESTINATION procgen2/licenses RENAME SDL3_image.txt)
