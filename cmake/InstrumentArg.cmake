# abassonic_instrument_arg(<out_var> <arguments...>)
#   Checks the INSTRUMENT option of abassonic_anagram_lv2_extras() and sets <out_var> to the argument to pass on to
#   AddAnagramMetadata.cmake ("-DINSTRUMENT=bass" or "-DINSTRUMENT=guitar"), or to nothing when INSTRUMENT is left out
#   (all instruments). Fails on anything else: another value, CMake's false-like values (OFF, FALSE, 0, ...), or the
#   keyword with no value, or INSTRUMENT given more than once (Darkglass allows one instrument; cmake_parse_arguments
#   would silently keep the last). It looks at the raw arguments, so it behaves the same on every CMake version the blocks
#   support (3.14 has no cmake_parse_arguments KEYWORDS_MISSING_VALUES, and before 3.31 an empty value leaves the
#   parsed variable undefined).
#
# SPDX-License-Identifier: ISC

include_guard(GLOBAL)

function(abassonic_instrument_arg OUT)
  set(_args ${ARGN})
  list(FIND _args "INSTRUMENT" _kw)
  if(_kw EQUAL -1)
    set(${OUT} "" PARENT_SCOPE)
    return()
  endif()
  set(_count 0)
  foreach(_a IN LISTS _args)
    if(_a STREQUAL "INSTRUMENT")
      math(EXPR _count "${_count} + 1")
    endif()
  endforeach()
  if(_count GREATER 1)
    message(FATAL_ERROR "abassonic_anagram_lv2_extras: INSTRUMENT given ${_count} times; give it once (bass or guitar)")
  endif()
  math(EXPR _val_idx "${_kw} + 1")
  list(LENGTH _args _n)
  set(_value "")
  if(_val_idx LESS _n)
    list(GET _args ${_val_idx} _value)
  endif()
  if(_value MATCHES "^(QUICK_POT|CATEGORY|INSTRUMENT|IMAGES_DIR)$")
    set(_value "") # the keyword was followed by the next keyword: no value
  endif()
  if(_value STREQUAL "")
    message(FATAL_ERROR "abassonic_anagram_lv2_extras: INSTRUMENT needs a value (bass or guitar); "
                        "leave it out for a block suited to all instruments")
  endif()
  if(NOT _value MATCHES "^(bass|guitar)$")
    message(FATAL_ERROR "abassonic_anagram_lv2_extras: INSTRUMENT must be bass or guitar, not '${_value}'")
  endif()
  set(${OUT} "-DINSTRUMENT=${_value}" PARENT_SCOPE)
endfunction()
