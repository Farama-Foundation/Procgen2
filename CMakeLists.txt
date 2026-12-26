cmake_minimum_required(VERSION 3.13...3.24)

project(ProcGen2)

if(SKBUILD)
    if(MSVC)
        # The copied DLL must load without a sibling C++ runtime in the wheel.
        set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    endif()
    include(native/SDL.cmake)
endif()

set(PROCGEN2_GAMES CoinRun Jumper Chaser CaveFlyer BossFight Maze Climber)
foreach(game IN LISTS PROCGEN2_GAMES)
    string(TOLOWER "${game}" game_dir)
    add_subdirectory("games/${game_dir}")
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
