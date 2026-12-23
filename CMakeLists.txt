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
  add_test(NAME abassonic_colour_vision
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_colour_vision.py)
  add_test(NAME abassonic_precision_frame
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_precision_frame.py)
  add_test(NAME abassonic_logo
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_logo.py)
  add_test(NAME abassonic_check_tools
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_check_tools.py)
  set_tests_properties(abassonic_precision_frame PROPERTIES SKIP_RETURN_CODE 77)   # no Blender installed
  set_tests_properties(abassonic_logo PROPERTIES SKIP_RETURN_CODE 77)              # no requirements-logo.txt installed
endif()
