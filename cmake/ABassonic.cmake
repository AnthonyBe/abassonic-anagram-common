# ABassonic Anagram blocks: shared CMake helpers.
#
# A block repo has this repo as a git submodule in common/ and, in its CMakeLists.txt:
#
#   include(common/cmake/ABassonic.cmake)        # fails with a clear message if the submodule is missing
#   abassonic_use_dpf(LOCAL_DIR "${MYBLOCK_DPF_DIR}")
#   dpf_add_plugin(MyBlock ...)
#   abassonic_anagram_lv2_extras(MyBlock
#       QUICK_POT  mix                 # lv2:symbol of the Quick Pot port
#       CATEGORY   dg:FilterBlock      # Darkglass block category (dg-properties.lv2)
#       INSTRUMENT bass)               # dg:betterSuitedFor; leave out for a block suited to all instruments
#   abassonic_add_common_tests()       # inside the block's "tests" option, after enable_testing()
#
# SPDX-License-Identifier: ISC

include_guard(GLOBAL)

get_filename_component(ABASSONIC_COMMON_DIR "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
set(ABASSONIC_COMMON_DIR "${ABASSONIC_COMMON_DIR}" CACHE INTERNAL "abassonic-anagram-common checkout")
file(READ "${ABASSONIC_COMMON_DIR}/VERSION" ABASSONIC_COMMON_VERSION)
string(STRIP "${ABASSONIC_COMMON_VERSION}" ABASSONIC_COMMON_VERSION)
message(STATUS "abassonic-anagram-common ${ABASSONIC_COMMON_VERSION}")

include("${CMAKE_CURRENT_LIST_DIR}/EmbedFile.cmake")

# ---------------------------------------------------------------------------------------------------------------------
# DPF, pinned once for every block

# The DPF commit all ABassonic blocks are built and tested with, so rebuilding a release tag gives the same plugin.
# Moving to a newer DPF is a common-repo release, and each block picks it up (and retests) in a release of its own.
set(ABASSONIC_DPF_COMMIT 15e45fe140c4ecefcf4cda7dcacf4af171f4819f) # develop, 2026-11-13

# abassonic_use_dpf([LOCAL_DIR <path>])
#   Makes dpf_add_plugin() available: from a local DPF checkout when LOCAL_DIR is set, otherwise fetched at the pin.
macro(abassonic_use_dpf)
  cmake_parse_arguments(_ABDPF "" "LOCAL_DIR" "" ${ARGN})
  if(_ABDPF_LOCAL_DIR)
    add_subdirectory("${_ABDPF_LOCAL_DIR}" dpf)
  else()
    include(FetchContent)
    FetchContent_Declare(DPF
      GIT_REPOSITORY https://github.com/DISTRHO/DPF.git
      GIT_TAG ${ABASSONIC_DPF_COMMIT}
      # no UPDATE_DISCONNECTED: an existing build folder must move to the pinned commit too
    )
    FetchContent_MakeAvailable(DPF)
  endif()
endmacro()

# ---------------------------------------------------------------------------------------------------------------------
# Anagram LV2 bundle extras

# abassonic_anagram_lv2_extras(<target> QUICK_POT <symbol> CATEGORY <dg:...Block> [INSTRUMENT <bass|guitar>]
#                              [IMAGES_DIR <dir>])
#   - copies <IMAGES_DIR>/anagram-block-on.png and -off.png (default: <block>/images) into the LV2 bundle
#   - after DPF's TTL generator: marks the Quick Pot port, adds the Darkglass category and (if given) the instrument,
#     and writes the ranges of non-integer control ports with a decimal point (see AddQuickPot.cmake,
#     AddAnagramMetadata.cmake). Without INSTRUMENT the Anagram treats the block as suited to all instruments.
function(abassonic_anagram_lv2_extras TARGET)
  cmake_parse_arguments(ARG "" "QUICK_POT;CATEGORY;INSTRUMENT;IMAGES_DIR" "" ${ARGN})
  foreach(_req QUICK_POT CATEGORY)
    if(NOT ARG_${_req})
      message(FATAL_ERROR "abassonic_anagram_lv2_extras: ${_req} is required")
    endif()
  endforeach()
  if(NOT ARG_IMAGES_DIR)
    set(ARG_IMAGES_DIR "${CMAKE_CURRENT_SOURCE_DIR}/images")
  endif()

  # Presence, not truth: INSTRUMENT OFF / FALSE / 0 must fail, not quietly mean "all instruments".
  set(_instrument_arg)
  if("INSTRUMENT" IN_LIST ARG_KEYWORDS_MISSING_VALUES)
    message(FATAL_ERROR "abassonic_anagram_lv2_extras: INSTRUMENT needs a value (bass or guitar); "
                        "leave it out for a block suited to all instruments")
  elseif(DEFINED ARG_INSTRUMENT)
    if(NOT ARG_INSTRUMENT MATCHES "^(bass|guitar)$")
      message(FATAL_ERROR "abassonic_anagram_lv2_extras: INSTRUMENT must be bass or guitar, not '${ARG_INSTRUMENT}'")
    endif()
    set(_instrument_arg "-DINSTRUMENT=${ARG_INSTRUMENT}")
  endif()

  get_target_property(_bundle ${TARGET} LV2_BUNDLE)
  if(NOT _bundle)
    message(FATAL_ERROR "abassonic_anagram_lv2_extras: ${TARGET} has no LV2 bundle (was it built with TARGETS lv2?)")
  endif()

  configure_file("${ARG_IMAGES_DIR}/anagram-block-off.png" "${_bundle}/anagram-block-off.png" COPYONLY)
  configure_file("${ARG_IMAGES_DIR}/anagram-block-on.png"  "${_bundle}/anagram-block-on.png"  COPYONLY)

  add_custom_command(TARGET ${TARGET}-lv2 POST_BUILD
    COMMAND ${CMAKE_COMMAND}
      -DBUNDLE_DIR=${_bundle}
      -DPORT_SYMBOL=${ARG_QUICK_POT}
      -P "${ABASSONIC_COMMON_DIR}/cmake/AddQuickPot.cmake"
    COMMAND ${CMAKE_COMMAND}
      -DBUNDLE_DIR=${_bundle}
      -DCATEGORY=${ARG_CATEGORY}
      ${_instrument_arg}
      -P "${ABASSONIC_COMMON_DIR}/cmake/AddAnagramMetadata.cmake"
    VERBATIM
  )
endfunction()

# ---------------------------------------------------------------------------------------------------------------------
# Tests

# abassonic_add_common_tests()
#   Registers the common repo's own tests with the block's ctest (call after enable_testing()).
function(abassonic_add_common_tests)
  add_test(NAME abassonic_ttl_patch
           COMMAND ${CMAKE_COMMAND} -DSRC_DIR=${ABASSONIC_COMMON_DIR}
                   -DWORK_DIR=${CMAKE_CURRENT_BINARY_DIR}/abassonic_ttl_patch_test
                   -P "${ABASSONIC_COMMON_DIR}/tests/test_ttl_patch.cmake")
endfunction()
