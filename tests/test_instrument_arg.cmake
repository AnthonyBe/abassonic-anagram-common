# Tests for cmake/InstrumentArg.cmake (run by ctest as abassonic_instrument_arg, or by hand):
#   cmake -DSRC_DIR=<repo> [-DWORK_DIR=<scratch folder>] -P tests/test_instrument_arg.cmake
# Each case runs in its own cmake -P so that a FATAL_ERROR can be checked. The generated case scripts go in WORK_DIR
# (default: a new folder in the system temp folder), never in the current folder, and are removed afterwards.
#
# SPDX-License-Identifier: ISC

cmake_minimum_required(VERSION 3.14...3.31)

set(_checks 0)
set(_failures 0)

if(NOT WORK_DIR)
  if(DEFINED ENV{TMPDIR} AND NOT "$ENV{TMPDIR}" STREQUAL "")
    set(_tmp "$ENV{TMPDIR}")
  elseif(DEFINED ENV{TEMP} AND NOT "$ENV{TEMP}" STREQUAL "")
    set(_tmp "$ENV{TEMP}")
  else()
    set(_tmp "/tmp")
  endif()
  string(RANDOM LENGTH 10 _rnd)
  set(WORK_DIR "${_tmp}/abassonic_instrument_arg_${_rnd}")
endif()
file(REMOVE_RECURSE "${WORK_DIR}")
file(MAKE_DIRECTORY "${WORK_DIR}")

function(case _name _expect_ok _expect_out)
  string(REPLACE ";" "\\;" _argline "${ARGN}")
  set(_script "${WORK_DIR}/case_${_name}.cmake")
  file(WRITE "${_script}" "include(\"${SRC_DIR}/cmake/InstrumentArg.cmake\")\nabassonic_instrument_arg(_out ${ARGN})\nmessage(\"OUT=[\${_out}]\")\n")
  execute_process(COMMAND ${CMAKE_COMMAND} -P "${_script}" RESULT_VARIABLE _rc OUTPUT_VARIABLE _o ERROR_VARIABLE _e)
  math(EXPR _c "${_checks} + 1")
  set(_checks ${_c} PARENT_SCOPE)
  set(_ok FALSE)
  if(_expect_ok AND _rc EQUAL 0 AND "${_e}" MATCHES "OUT=\\[${_expect_out}\\]")
    set(_ok TRUE)
  elseif(NOT _expect_ok AND NOT _rc EQUAL 0)
    set(_ok TRUE)
  endif()
  if(NOT _ok)
    math(EXPR _f "${_failures} + 1")
    set(_failures ${_f} PARENT_SCOPE)
    message("    FAIL: ${_name} (rc=${_rc}) ${_e}")
  endif()
endfunction()

# happy path
case(omitted       TRUE  ""                     QUICK_POT mode CATEGORY dg:UtilityBlock)
case(bass          TRUE  "-DINSTRUMENT=bass"    QUICK_POT mix CATEGORY dg:FilterBlock INSTRUMENT bass)
case(guitar_first  TRUE  "-DINSTRUMENT=guitar"  INSTRUMENT guitar QUICK_POT mix CATEGORY dg:FilterBlock)
# edge cases: all must fail
case(off           FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT OFF)
case(false         FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT FALSE)
case(zero          FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT 0)
case(notfound      FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT NOTFOUND)
case(drums         FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT drums)
case(upper         FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT Bass)
case(trailing      FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT)
case(empty         FALSE "" QUICK_POT mode CATEGORY dg:UtilityBlock INSTRUMENT "\"\"")
case(next_keyword  FALSE "" QUICK_POT mode INSTRUMENT CATEGORY dg:UtilityBlock)
case(repeated      FALSE "" QUICK_POT mix CATEGORY dg:FilterBlock INSTRUMENT bass INSTRUMENT guitar)
case(repeated_bad  FALSE "" QUICK_POT mix CATEGORY dg:FilterBlock INSTRUMENT bass INSTRUMENT drums)

file(REMOVE_RECURSE "${WORK_DIR}")

message("instrument argument tests: ${_checks} checks, ${_failures} failed")
if(_failures GREATER 0)
  message(FATAL_ERROR "instrument argument tests failed")
endif()
