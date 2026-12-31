cmake_minimum_required(VERSION 3.14)
project(ThreeWayValveTests CXX)

# C++ Standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Enable testing
enable_testing()

# Google Test
include(FetchContent)
FetchContent_Declare(
  googletest
  GIT_REPOSITORY https://github.com/google/googletest.git
  GIT_TAG        v1.14.0
)
# For Windows: Prevent overriding the parent project's compiler/linker settings
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

# The component under test, built once for both test programs
add_library(three_way_valve STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/../../components/three_way_valve/valve/three_way_valve.cpp
)
target_include_directories(three_way_valve PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_executable(test_curve_functions test_curve_functions.cpp)
add_executable(test_valve_control test_valve_control.cpp)

target_link_libraries(test_curve_functions three_way_valve gtest_main)
target_link_libraries(test_valve_control three_way_valve gtest_main)

add_test(NAME CurveFunctions COMMAND test_curve_functions)
add_test(NAME ValveControl COMMAND test_valve_control)

if(NOT MSVC)
    target_compile_options(three_way_valve PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(test_curve_functions PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(test_valve_control PRIVATE -Wall -Wextra -Wpedantic)
endif()
