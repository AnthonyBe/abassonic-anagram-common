# abassonic-anagram-common: shared build scripts and tools for ABassonic's Darkglass Anagram blocks.
# Blocks use this repo as a git submodule (see README.md). Building it on its own only runs its tests:
#
#   cmake -S . -B build && cmake --build build && (cd build && ctest)
#
# SPDX-License-Identifier: ISC

cmake_minimum_required(VERSION 3.14...3.31)
project(abassonic_anagram_common NONE)

include(cmake/ABassonic.cmake)

enable_testing()
abassonic_add_common_tests()

find_package(Python3 COMPONENTS Interpreter)
if(Python3_FOUND)
  add_test(NAME abassonic_block_images
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_block_images.py)
endif()
