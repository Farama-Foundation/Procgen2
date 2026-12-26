cmake_minimum_required(VERSION 3.13)
project(Hovercraft LANGUAGES CXX)

find_package(SDL3 REQUIRED)
find_package(SDL3_image REQUIRED)

add_library(Hovercraft SHARED hovercraft.cpp ../../native/contest.cpp)
target_compile_features(Hovercraft PRIVATE cxx_std_14)
target_compile_definitions(Hovercraft PRIVATE PROCGEN2_GAME_NAME="Hovercraft")
target_link_libraries(Hovercraft PRIVATE SDL3::SDL3 SDL3_image::SDL3_image)
