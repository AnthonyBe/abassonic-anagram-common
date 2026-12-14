# Marks one LV2 control port as the Anagram "Quick Pot" in an already-generated plugin TTL.
#
# DPF has no built-in way to emit dg:quickPot, so this patches the generated file after the
# TTL generator ran:   lv2:designation dg:quickPot ;
#
# Usage:  cmake -DBUNDLE_DIR=<path/to/Plugin.lv2> -DPORT_SYMBOL=<lv2:symbol> -P AddQuickPot.cmake
#
# The plugin TTL is found by searching the bundle for the one that declares the port, so it does
# not depend on how DPF names that file. The script fails the build loudly if the port cannot be
# found, rather than silently shipping a plugin without a Quick Pot.

if(NOT BUNDLE_DIR OR NOT PORT_SYMBOL)
  message(FATAL_ERROR "AddQuickPot: BUNDLE_DIR and PORT_SYMBOL must be set")
endif()

file(GLOB _ttl_files "${BUNDLE_DIR}/*.ttl")
set(_needle "lv2:symbol \"${PORT_SYMBOL}\" ;")
set(_target_file "")

foreach(_f IN LISTS _ttl_files)
  get_filename_component(_name "${_f}" NAME)
  if(_name STREQUAL "manifest.ttl" OR _name STREQUAL "presets.ttl")
    continue()
  endif()
  file(READ "${_f}" _content)
  string(FIND "${_content}" "${_needle}" _pos)
  if(NOT _pos EQUAL -1)
    set(_target_file "${_f}")
    break()
  endif()
endforeach()

if(NOT _target_file)
  message(FATAL_ERROR "AddQuickPot: no TTL in ${BUNDLE_DIR} declares a port with symbol '${PORT_SYMBOL}' (did the TTL generator run?)")
endif()

file(READ "${_target_file}" _ttl)

if("${_ttl}" MATCHES "dg:quickPot")
  return() # already patched (incremental build)
endif()

string(REPLACE "${_needle}" "${_needle}\n        lv2:designation dg:quickPot ;" _patched "${_ttl}")
file(WRITE "${_target_file}" "${_patched}")
get_filename_component(_name "${_target_file}" NAME)
message(STATUS "AddQuickPot: '${PORT_SYMBOL}' is now the Quick Pot in ${_name}")
