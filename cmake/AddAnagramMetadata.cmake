# Adds Darkglass-specific metadata to an already-generated plugin TTL (DPF can't emit these itself):
#
#   - a Darkglass block category next to the LV2 one:   a lv2:FilterPlugin, dg:FilterBlock, lv2:Plugin, ...
#   - the instrument the block is meant for, if any:      dg:betterSuitedFor dg:bass ;   (only with INSTRUMENT; without
#     it the Anagram treats the block as suited to all instruments, per Darkglass's CATEGORIES.md)
#   - decimal ranges on non-integer control ports:        lv2:maximum 12.0 ;   (DPF writes "12", which the Darkglass
#     validator reports as a pedantic note for a port without lv2:integer)
#
# Both properties are defined in Darkglass's LV2-Extensions (dg-properties.lv2).
#
# Usage:  cmake -DBUNDLE_DIR=<path/to/Plugin.lv2> -DCATEGORY=dg:FilterBlock [-DINSTRUMENT=bass|guitar]
#               -P AddAnagramMetadata.cmake
#
# The plugin TTL is the one in the bundle that has dg:abbreviation. Running the script again changes nothing.
# Ports may contain the nested lv2:scalePoint blocks of a list parameter.
# It fails the build loudly if something it expects is missing, rather than shipping a bundle without it.

cmake_minimum_required(VERSION 3.14...3.31) # same range as the project (sets policies for this script)

if(NOT BUNDLE_DIR OR NOT CATEGORY)
  message(FATAL_ERROR "AddAnagramMetadata: BUNDLE_DIR and CATEGORY must be set")
endif()
# Presence, not truth: CMake treats OFF, FALSE, 0, NOTFOUND (and "") as false, and those must fail like any other
# wrong value instead of quietly meaning "no instrument". Only leaving -DINSTRUMENT out means all instruments.
if(DEFINED INSTRUMENT AND NOT INSTRUMENT MATCHES "^(bass|guitar)$")
  message(FATAL_ERROR "AddAnagramMetadata: INSTRUMENT must be bass or guitar (or left out, for all instruments), "
                      "not '${INSTRUMENT}'")
endif()

file(GLOB _ttl_files "${BUNDLE_DIR}/*.ttl")
set(_target_file "")
foreach(_f IN LISTS _ttl_files)
  get_filename_component(_name "${_f}" NAME)
  if(_name STREQUAL "manifest.ttl" OR _name STREQUAL "presets.ttl")
    continue()
  endif()
  file(READ "${_f}" _content)
  string(FIND "${_content}" "dg:abbreviation" _pos)
  if(NOT _pos EQUAL -1)
    set(_target_file "${_f}")
    break()
  endif()
endforeach()
if(NOT _target_file)
  message(FATAL_ERROR "AddAnagramMetadata: no TTL in ${BUNDLE_DIR} has dg:abbreviation (did the TTL generator run?)")
endif()

file(READ "${_target_file}" _ttl)
set(_orig "${_ttl}")

# 1. block category, on the plugin's own type line (4-space indent; ports are indented 8)
if(NOT _ttl MATCHES "\n    a [^;\n]*lv2:Plugin")
  message(FATAL_ERROR "AddAnagramMetadata: no plugin type line ('a ... lv2:Plugin') in ${_target_file}")
endif()
string(FIND "${_ttl}" ", ${CATEGORY}," _has_cat)
if(_has_cat EQUAL -1)
  string(REGEX REPLACE "(\n    a [^;\n]*)(lv2:Plugin)" "\\1${CATEGORY}, \\2" _ttl "${_ttl}")
endif()

# 2. instrument, right after the abbreviation. Any existing line goes first, so an incremental build that changes or
#    drops INSTRUMENT (without DPF regenerating the TTL) doesn't keep the old value. Darkglass allows only one value.
string(REGEX REPLACE "\n    dg:betterSuitedFor dg:[A-Za-z]+ ;" "" _ttl "${_ttl}")
if(DEFINED INSTRUMENT)
  string(REGEX REPLACE "(\n    dg:abbreviation \"[^\"]*\" ;)" "\\1\n    dg:betterSuitedFor dg:${INSTRUMENT} ;" _ttl "${_ttl}")
endif()

# 3. decimal ranges on control ports without lv2:integer: each top-level [ ... ] block (a port, or the maintainer)
#    is checked on its own. A port may hold one level of nested blocks: the lv2:scalePoint [ ... ] entries of a list
#    (lv2:enumeration) parameter. Anything else (deeper nesting, a stray "]", an unclosed "[") fails the build instead
#    of being patched in the wrong place.
set(_out "")
set(_rest "${_ttl}")
while(TRUE)
  string(FIND "${_rest}" "[" _open)
  if(_open EQUAL -1)
    break()
  endif()
  math(EXPR _after "${_open} + 1")
  string(SUBSTRING "${_rest}" 0 ${_after} _head)   # text between blocks, plus this block's "["
  string(SUBSTRING "${_rest}" ${_after} -1 _rest)
  string(FIND "${_head}" "]" _stray)
  if(NOT _stray EQUAL -1)
    message(FATAL_ERROR "AddAnagramMetadata: unmatched ] in ${_target_file}")
  endif()
  # collect the block up to its matching "]"
  set(_block "")
  set(_depth 1)
  while(_depth GREATER 0)
    string(FIND "${_rest}" "]" _close)
    if(_close EQUAL -1)
      message(FATAL_ERROR "AddAnagramMetadata: unclosed [ in ${_target_file}")
    endif()
    string(FIND "${_rest}" "[" _inner)
    if(NOT _inner EQUAL -1 AND _inner LESS _close)
      math(EXPR _depth "${_depth} + 1")
      if(_depth GREATER 2)
        message(FATAL_ERROR "AddAnagramMetadata: [ ] nested more than one level deep in ${_target_file}")
      endif()
      math(EXPR _after "${_inner} + 1")
    else()
      math(EXPR _depth "${_depth} - 1")
      if(_depth EQUAL 0)
        string(SUBSTRING "${_rest}" 0 ${_close} _piece)
        string(APPEND _block "${_piece}")
        math(EXPR _after "${_close} + 1")
        string(SUBSTRING "${_rest}" ${_after} -1 _rest)  # past this block's own "]"
        break()
      endif()
      math(EXPR _after "${_close} + 1")
    endif()
    string(SUBSTRING "${_rest}" 0 ${_after} _piece)
    string(APPEND _block "${_piece}")
    string(SUBSTRING "${_rest}" ${_after} -1 _rest)
  endwhile()
  if(_block MATCHES "lv2:ControlPort" AND NOT _block MATCHES "lv2:integer")
    string(REGEX REPLACE "(lv2:(default|minimum|maximum) -?[0-9]+) ;" "\\1.0 ;" _block "${_block}")
  endif()
  string(APPEND _out "${_head}${_block}]")
endwhile()
string(FIND "${_rest}" "]" _stray)
if(NOT _stray EQUAL -1)
  message(FATAL_ERROR "AddAnagramMetadata: unmatched ] in ${_target_file}")
endif()
string(APPEND _out "${_rest}")
set(_ttl "${_out}")

if(DEFINED INSTRUMENT)
  if(NOT _ttl MATCHES "dg:betterSuitedFor dg:${INSTRUMENT} ;")
    message(FATAL_ERROR "AddAnagramMetadata: couldn't add dg:betterSuitedFor (no dg:abbreviation line?) in ${_target_file}")
  endif()
  set(_instrument_msg "dg:betterSuitedFor dg:${INSTRUMENT}")
else()
  set(_instrument_msg "no instrument (all instruments)")
endif()

if(NOT "${_ttl}" STREQUAL "${_orig}")
  file(WRITE "${_target_file}" "${_ttl}")
  get_filename_component(_name "${_target_file}" NAME)
  message(STATUS "AddAnagramMetadata: ${CATEGORY}, ${_instrument_msg} and decimal ranges in ${_name}")
endif()
