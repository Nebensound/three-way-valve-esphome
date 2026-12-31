# The entry the pipeline's check of C and C++ builds; the tests stand below.
cmake_minimum_required(VERSION 3.14)
project(ThreeWayValve CXX)
enable_testing()
add_subdirectory(tests/cpp)
