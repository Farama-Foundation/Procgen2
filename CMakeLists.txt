cmake_minimum_required(VERSION 3.13)

project(ProcGen2)

if(SKBUILD)
    include(native/SDL.cmake)
endif()

set(PROCGEN2_GAMES CoinRun Jumper Chaser CaveFlyer BossFight Maze Climber)
foreach(game IN LISTS PROCGEN2_GAMES)
    string(TOLOWER "${game}" game_dir)
    add_subdirectory("games/${game_dir}")
endforeach()

if(SKBUILD)
    install(TARGETS ${PROCGEN2_GAMES}
            LIBRARY DESTINATION procgen2/lib
            RUNTIME DESTINATION procgen2/lib)
    install(DIRECTORY assets DESTINATION procgen2 FILES_MATCHING PATTERN "*.png")
endif()
