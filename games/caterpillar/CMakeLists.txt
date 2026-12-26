cmake_minimum_required(VERSION 3.13)
project(Caterpillar LANGUAGES CXX)

find_package(SDL3 REQUIRED)
find_package(SDL3_image REQUIRED)

add_library(Caterpillar SHARED caterpillar.cpp ../../native/contest.cpp)
target_compile_features(Caterpillar PRIVATE cxx_std_14)
target_compile_definitions(Caterpillar PRIVATE PROCGEN2_GAME_NAME="Caterpillar")
target_link_libraries(Caterpillar PRIVATE SDL3::SDL3 SDL3_image::SDL3_image)
