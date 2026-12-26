cmake_minimum_required(VERSION 3.13)
project(SafeZone LANGUAGES CXX)

find_package(SDL3 REQUIRED)
find_package(SDL3_image REQUIRED)

add_library(SafeZone SHARED safezone.cpp ../../native/contest.cpp)
target_compile_features(SafeZone PRIVATE cxx_std_14)
target_compile_definitions(SafeZone PRIVATE PROCGEN2_GAME_NAME="SafeZone")
target_link_libraries(SafeZone PRIVATE SDL3::SDL3 SDL3_image::SDL3_image)
