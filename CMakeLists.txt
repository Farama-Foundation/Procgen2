cmake_minimum_required(VERSION 3.13...3.24)

project(ProcGen2)

if(SKBUILD)
    if(MSVC)
        # The copied DLL must load without a sibling C++ runtime in the wheel.
        set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    endif()
    include(native/SDL.cmake)
endif()

# Each game declares its library name in its own CMake project.
file(GLOB game_projects CONFIGURE_DEPENDS RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}"
     "games/*/CMakeLists.txt")
set(PROCGEN2_GAMES)
foreach(project_file IN LISTS game_projects)
    get_filename_component(game_dir "${project_file}" DIRECTORY)
    add_subdirectory("${game_dir}")
    get_directory_property(game DIRECTORY "${game_dir}" DEFINITION PROJECT_NAME)
    list(APPEND PROCGEN2_GAMES "${game}")
    if(WIN32)
        # Match the lib<Name>.dll path used by the Gymnasium wrappers.
        set_target_properties(${game} PROPERTIES PREFIX "lib")
        target_compile_definitions(${game} PRIVATE _USE_MATH_DEFINES NOMINMAX)
        # MSVC requires C++20 for the games' designated initializers.
        target_compile_features(${game} PRIVATE cxx_std_20)
    endif()
endforeach()

if(SKBUILD)
    install(TARGETS ${PROCGEN2_GAMES}
            LIBRARY DESTINATION procgen2/lib
            RUNTIME DESTINATION procgen2/lib)
    install(DIRECTORY assets DESTINATION procgen2 FILES_MATCHING PATTERN "*.png")
endif()
