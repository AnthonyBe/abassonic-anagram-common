# Tests for cmake/InstrumentArg.cmake (run by ctest as abassonic_instrument_arg, or by hand):
#   cmake -DSRC_DIR=<repo> -P tests/test_instrument_arg.cmake
# Each case runs in its own cmake -P so that a FATAL_ERROR can be checked.
#
# SPDX-License-Identifier: ISC

cmake_minimum_required(VERSION 3.14...3.31)

set(_checks 0)
set(_failures 0)

function(case _name _expect_ok _expect_out)
  string(REPLACE ";" "\\;" _argline "${ARGN}")
  set(_script "${CMAKE_CURRENT_BINARY_DIR}/instrument_case.cmake")
  if(NOT CMAKE_CURRENT_BINARY_DIR)
    set(_script "/tmp/abassonic_instrument_case_${_name}.cmake")
  endif()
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

message("instrument argument tests: ${_checks} checks, ${_failures} failed")
if(_failures GREATER 0)
  message(FATAL_ERROR "instrument argument tests failed")
endif()
