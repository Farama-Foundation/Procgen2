cmake_minimum_required(VERSION 3.13)
project(GemJourney LANGUAGES CXX)

find_package(SDL3 REQUIRED)
find_package(SDL3_image REQUIRED)

add_library(GemJourney SHARED gemjourney.cpp ../../native/contest.cpp)
target_compile_features(GemJourney PRIVATE cxx_std_14)
target_compile_definitions(GemJourney PRIVATE PROCGEN2_GAME_NAME="GemJourney")
target_link_libraries(GemJourney PRIVATE SDL3::SDL3 SDL3_image::SDL3_image)
