cmake_minimum_required(VERSION 3.20)
project(ClassicNpcTrace LANGUAGES CXX C)

set(G3SDK_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../../../gothic3sdk" CACHE PATH "Local Gothic 3 SDK")
set(G3SDK_BINDING_ONLY ON CACHE BOOL "Only build Genome bindings")
add_subdirectory("${G3SDK_DIR}" sdk EXCLUDE_FROM_ALL)
include("${G3SDK_DIR}/cmake/Setup.cmake")

add_library(Script_BeliarNpcTrace SHARED Plugin.cpp)
target_link_libraries(Script_BeliarNpcTrace PRIVATE g3sdk::g3::Script version)
target_gothic_script_options(Script_BeliarNpcTrace)
target_compile_options(Script_BeliarNpcTrace PRIVATE /EHsc)

enable_testing()
add_executable(TraceTests Tests.cpp)
target_compile_features(TraceTests PRIVATE cxx_std_17)
target_compile_options(TraceTests PRIVATE /EHsc)
add_test(NAME TraceTests COMMAND TraceTests)
