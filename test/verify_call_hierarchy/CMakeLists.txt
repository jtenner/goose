cmake_minimum_required(VERSION 3.27)
project(verify_call_hierarchy C CXX)

# Use the compiler's normal dependencies and flags. Replace only its entry
# translation unit with a driver that includes that same source unchanged.
add_subdirectory(../.. goose)
get_target_property(driver_sources goose SOURCES)
list(REMOVE_ITEM driver_sources src/main.cpp)
set_property(TARGET goose PROPERTY SOURCES ${driver_sources}
    "${CMAKE_CURRENT_SOURCE_DIR}/driver.cpp")
