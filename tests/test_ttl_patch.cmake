# Tests for the post-build TTL patches (cmake/AddQuickPot.cmake, cmake/AddAnagramMetadata.cmake), shared by every block.
#
# Plain CMake script, run by ctest (abassonic_ttl_patch) or by hand:
#   cmake -DSRC_DIR=<project root> -DWORK_DIR=<scratch folder> -P tests/test_ttl_patch.cmake
# Each case writes a small DPF-style plugin TTL into WORK_DIR, runs the scripts on it, and checks the result.

cmake_minimum_required(VERSION 3.14...3.31)

if(NOT SRC_DIR OR NOT WORK_DIR)
  message(FATAL_ERROR "set SRC_DIR and WORK_DIR")
endif()

set(_checks 0)
set(_failures 0)

# the checks use plain substring tests, so expected text can hold ';' and quotes without regex escaping
function(record _ok _msg)
  math(EXPR _c "${_checks} + 1")
  set(_checks ${_c} PARENT_SCOPE)
  if(NOT _ok)
    math(EXPR _f "${_failures} + 1")
    set(_failures ${_f} PARENT_SCOPE)
    message("    FAIL: ${_msg}")
  endif()
endfunction()

macro(expect_contains _text _needle _msg)
  string(FIND "${_text}" "${_needle}" _pos)
  if(_pos EQUAL -1)
    record(FALSE "${_msg}")
  else()
    record(TRUE "${_msg}")
  endif()
endmacro()

macro(expect_not_contains _text _needle _msg)
  string(FIND "${_text}" "${_needle}" _pos)
  if(_pos EQUAL -1)
    record(TRUE "${_msg}")
  else()
    record(FALSE "${_msg}")
  endif()
endmacro()

macro(expect_ok _rc _msg)
  if("${_rc}" STREQUAL "0")
    record(TRUE "${_msg}")
  else()
    record(FALSE "${_msg} (exit ${_rc})")
  endif()
endmacro()

macro(expect_fail _rc _msg)
  if("${_rc}" STREQUAL "0")
    record(FALSE "${_msg}")
  else()
    record(TRUE "${_msg}")
  endif()
endmacro()

macro(expect_equal _a _b _msg)
  if("${_a}" STREQUAL "${_b}")
    record(TRUE "${_msg}")
  else()
    record(FALSE "${_msg} ('${_a}' vs '${_b}')")
  endif()
endmacro()

function(count_of _haystack _needle _outvar)
  string(REPLACE "${_needle}" "" _stripped "${_haystack}")
  string(LENGTH "${_haystack}" _a)
  string(LENGTH "${_stripped}" _b)
  string(LENGTH "${_needle}" _n)
  math(EXPR _c "(${_a} - ${_b}) / ${_n}")
  set(${_outvar} ${_c} PARENT_SCOPE)
endfunction()

# a cut-down version of what DPF writes for Monofy, plus two extra ports that cover the remaining cases
set(_sample [=[@prefix dg:    <http://www.darkglass.com/lv2/ns#> .
@prefix lv2:   <http://lv2plug.in/ns/lv2core#> .

<urn:monofy:anagram>
    a lv2:UtilityPlugin, lv2:Plugin, doap:Project ;

    lv2:port [
        a lv2:InputPort, lv2:ControlPort ;
        lv2:index 6 ;
        lv2:name "Mode" ;
        lv2:symbol "mode" ;
        lv2:default 0 ;
        lv2:minimum 0 ;
        lv2:maximum 5 ;
        lv2:portProperty lv2:enumeration ;
        lv2:scalePoint [
            rdfs:label  "Stereo" ;
            rdf:value 0 ;
        ] ,
        [
            rdfs:label  "Mono Sum" ;
            rdf:value 1 ;
        ] ;
        lv2:portProperty lv2:integer ;
    ] ,
    [
        a lv2:InputPort, lv2:ControlPort ;
        lv2:index 8 ;
        lv2:name "Width" ;
        lv2:symbol "width" ;
        lv2:default 100 ;
        lv2:minimum 0 ;
        lv2:maximum 100 ;
        unit:unit unit:pc ;
        lv2:portProperty lv2:integer ;
    ] ,
    [
        a lv2:InputPort, lv2:ControlPort ;
        lv2:index 11 ;
        lv2:name "Level" ;
        lv2:symbol "level" ;
        lv2:default 0 ;
        lv2:minimum -24 ;
        lv2:maximum 12 ;
        unit:unit unit:db ;
    ] ,
    [
        a lv2:InputPort, lv2:ControlPort ;
        lv2:index 12 ;
        lv2:name "Curve" ;
        lv2:symbol "curve" ;
        lv2:default 1 ;
        lv2:minimum 0 ;
        lv2:maximum 2 ;
        lv2:scalePoint [
            rdfs:label  "Soft" ;
            rdf:value 0 ;
        ] ;
    ] ,
    [
        a lv2:InputPort, lv2:ControlPort ;
        lv2:index 13 ;
        lv2:name "Fine" ;
        lv2:symbol "fine" ;
        lv2:default 0.5 ;
        lv2:minimum -1.25 ;
        lv2:maximum 1e-05 ;
    ] ,
    [
        a lv2:OutputPort, lv2:ControlPort ;
        lv2:index 14 ;
        lv2:name "Meter" ;
        lv2:symbol "meter" ;
        lv2:minimum 0 ;
        lv2:maximum 1 ;
    ] ;

    dg:abbreviation "MFY" ;
    dg:blockImageOff <anagram-block-off.png> ;

    doap:maintainer [
        foaf:name "Anthony 12" ;
    ] ;

    doap:license <http://spdx.org/licenses/ISC> .
]=])

function(make_bundle _name _content _outdir)
  set(_dir "${WORK_DIR}/${_name}.lv2")
  file(REMOVE_RECURSE "${_dir}")
  file(MAKE_DIRECTORY "${_dir}")
  file(WRITE "${_dir}/Plugin_dsp.ttl" "${_content}")
  file(WRITE "${_dir}/manifest.ttl" "<urn:monofy:anagram> a lv2:Plugin ; dg:abbreviation \"NOT ME\" .\n")
  set(${_outdir} "${_dir}" PARENT_SCOPE)
endfunction()

function(run_meta _dir _rc)
  execute_process(COMMAND ${CMAKE_COMMAND} -DBUNDLE_DIR=${_dir} -DCATEGORY=dg:UtilityBlock -DINSTRUMENT=bass
                          -P ${SRC_DIR}/cmake/AddAnagramMetadata.cmake
                  RESULT_VARIABLE _r OUTPUT_QUIET ERROR_QUIET)
  set(${_rc} ${_r} PARENT_SCOPE)
endfunction()

function(run_quickpot _dir _symbol _rc)
  execute_process(COMMAND ${CMAKE_COMMAND} -DBUNDLE_DIR=${_dir} -DPORT_SYMBOL=${_symbol}
                          -P ${SRC_DIR}/cmake/AddQuickPot.cmake
                  RESULT_VARIABLE _r OUTPUT_QUIET ERROR_QUIET)
  set(${_rc} ${_r} PARENT_SCOPE)
endfunction()

# --- happy path: both patches, as the build runs them
make_bundle(happy "${_sample}" _dir)
run_quickpot("${_dir}" mode _rc1)
run_meta("${_dir}" _rc2)
file(READ "${_dir}/Plugin_dsp.ttl" _t)
expect_ok("${_rc1}" "AddQuickPot succeeds")
expect_ok("${_rc2}" "AddAnagramMetadata succeeds")
expect_contains("${_t}" "\n    a lv2:UtilityPlugin, dg:UtilityBlock, lv2:Plugin, doap:Project ;" "category added to the plugin type line")
expect_contains("${_t}" "dg:abbreviation \"MFY\" ;\n    dg:betterSuitedFor dg:bass ;" "instrument added right after the abbreviation")
expect_contains("${_t}" "lv2:symbol \"mode\" ;\n        lv2:designation dg:quickPot ;" "Quick Pot on mode")
expect_contains("${_t}" "lv2:symbol \"level\" ;\n        lv2:default 0.0 ;\n        lv2:minimum -24.0 ;\n        lv2:maximum 12.0 ;" "Level ranges written as decimals")
expect_contains("${_t}" "lv2:default 0 ;\n        lv2:minimum 0 ;\n        lv2:maximum 5 ;" "list port (Mode, lv2:integer) left as integers")
expect_contains("${_t}" "            rdfs:label  \"Stereo\" ;\n            rdf:value 0 ;\n        ] ,\n        [\n            rdfs:label  \"Mono Sum\" ;\n            rdf:value 1 ;\n        ] ;\n        lv2:portProperty lv2:integer ;\n    ] ," "Mode's scale points kept intact, port closed in the right place")
expect_contains("${_t}" "lv2:symbol \"width\" ;\n        lv2:default 100 ;\n        lv2:minimum 0 ;\n        lv2:maximum 100 ;" "integer port (Width) left as integers")
expect_contains("${_t}" "lv2:symbol \"curve\" ;\n        lv2:default 1.0 ;\n        lv2:minimum 0.0 ;\n        lv2:maximum 2.0 ;" "non-integer port with scale points gets decimals")
expect_contains("${_t}" "rdfs:label  \"Soft\" ;\n            rdf:value 0 ;" "scale point values never touched")
expect_contains("${_t}" "lv2:default 0.5 ;\n        lv2:minimum -1.25 ;\n        lv2:maximum 1e-05 ;" "values with decimals or exponents untouched")
expect_contains("${_t}" "lv2:symbol \"meter\" ;\n        lv2:minimum 0.0 ;\n        lv2:maximum 1.0 ;" "non-integer output control port gets decimals too")
expect_contains("${_t}" "foaf:name \"Anthony 12\" ;" "maintainer block untouched")
file(READ "${_dir}/manifest.ttl" _m)
expect_not_contains("${_m}" "betterSuitedFor" "manifest.ttl is never patched")
count_of("${_t}" "dg:UtilityBlock" _n_cat)
count_of("${_t}" "dg:betterSuitedFor" _n_bass)
count_of("${_t}" "dg:quickPot" _n_qp)
expect_equal("${_n_cat}/${_n_bass}/${_n_qp}" "1/1/1" "each property added exactly once")
# everything apart from the intended edits is byte-for-byte the input
set(_undo "${_t}")
string(REPLACE "dg:UtilityBlock, " "" _undo "${_undo}")
string(REPLACE "\n    dg:betterSuitedFor dg:bass ;" "" _undo "${_undo}")
string(REPLACE "\n        lv2:designation dg:quickPot ;" "" _undo "${_undo}")
string(REPLACE "lv2:default 0.0 ;\n        lv2:minimum -24.0 ;\n        lv2:maximum 12.0 ;" "lv2:default 0 ;\n        lv2:minimum -24 ;\n        lv2:maximum 12 ;" _undo "${_undo}")
string(REPLACE "lv2:default 1.0 ;\n        lv2:minimum 0.0 ;\n        lv2:maximum 2.0 ;" "lv2:default 1 ;\n        lv2:minimum 0 ;\n        lv2:maximum 2 ;" _undo "${_undo}")
string(REPLACE "lv2:minimum 0.0 ;\n        lv2:maximum 1.0 ;" "lv2:minimum 0 ;\n        lv2:maximum 1 ;" _undo "${_undo}")
expect_equal("${_undo}" "${_sample}" "nothing else in the file changed")

# --- edge: running again (incremental build) changes nothing
run_quickpot("${_dir}" mode _rc1)
run_meta("${_dir}" _rc2)
file(READ "${_dir}/Plugin_dsp.ttl" _t2)
expect_ok("${_rc1}" "second AddQuickPot run succeeds")
expect_ok("${_rc2}" "second AddAnagramMetadata run succeeds")
if("${_t2}" STREQUAL "${_t}")
  record(TRUE "second run leaves the file unchanged")
else()
  record(FALSE "second run leaves the file unchanged")
endif()

# --- edge: a TTL without dg:abbreviation fails the build
string(REPLACE "    dg:abbreviation \"MFY\" ;\n" "" _no_abbr "${_sample}")
make_bundle(noabbr "${_no_abbr}" _dir)
file(WRITE "${_dir}/manifest.ttl" "<urn:x> a lv2:Plugin .\n")
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails without dg:abbreviation")

# --- edge: no plugin type line fails the build
string(REPLACE "    a lv2:UtilityPlugin, lv2:Plugin, doap:Project ;\n" "" _no_type "${_sample}")
make_bundle(notype "${_no_type}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails without a plugin type line")

# --- edge: unbalanced brackets fail the build
string(REPLACE "        foaf:name \"Anthony 12\" ;\n    ] ;" "        foaf:name \"Anthony 12\" ;" _unbalanced "${_sample}")
make_bundle(unbalanced "${_unbalanced}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails on unbalanced [ ]")

# --- edge: an unclosed scale point inside a port
string(REPLACE "            rdf:value 1 ;\n        ] ;" "            rdf:value 1 ;\n        ;" _unclosed_sp "${_sample}")
make_bundle(unclosedsp "${_unclosed_sp}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails on an unclosed scale point")

# --- edge: an extra "]", nesting two levels deep, a stray "]" before any block
make_bundle(extraclose "${_sample}]\n" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails on an extra ] at the end")
string(REPLACE "            rdfs:label  \"Soft\" ;" "            rdfs:label  \"Soft\" ;\n            rdfs:seeAlso [ rdfs:label \"x\" ] ;" _deep "${_sample}")
make_bundle(deep "${_deep}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails on [ ] nested two levels deep")
string(REPLACE "<urn:monofy:anagram>" "<urn:monofy:anagram> ]" _stray "${_sample}")
make_bundle(stray "${_stray}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails on a ] before any [")

# --- edge: an already patched file whose type line has lost lv2:Plugin still fails
file(READ "${WORK_DIR}/happy.lv2/Plugin_dsp.ttl" _patched)
string(REPLACE "dg:UtilityBlock, lv2:Plugin, doap:Project" "dg:UtilityBlock, doap:Project" _lost "${_patched}")
make_bundle(losttype "${_lost}" _dir)
run_meta("${_dir}" _rc)
expect_fail("${_rc}" "fails when the type line has no lv2:Plugin, even with the category present")

# --- edge: missing arguments, an empty bundle, an unknown Quick Pot port
execute_process(COMMAND ${CMAKE_COMMAND} -DBUNDLE_DIR=${WORK_DIR} -P ${SRC_DIR}/cmake/AddAnagramMetadata.cmake
                RESULT_VARIABLE _rc OUTPUT_QUIET ERROR_QUIET)
expect_fail("${_rc}" "fails without CATEGORY")
file(REMOVE_RECURSE "${WORK_DIR}/empty.lv2")
file(MAKE_DIRECTORY "${WORK_DIR}/empty.lv2")
run_meta("${WORK_DIR}/empty.lv2" _rc)
expect_fail("${_rc}" "fails on a bundle with no TTL")
run_quickpot("${WORK_DIR}/happy.lv2" nosuchport _rc)
expect_fail("${_rc}" "AddQuickPot fails for a port that doesn't exist")

# --- instrument is optional: without it there is no dg:betterSuitedFor (suited to all instruments)
function(run_meta_with _dir _rc)
  execute_process(COMMAND ${CMAKE_COMMAND} -DBUNDLE_DIR=${_dir} -DCATEGORY=dg:UtilityBlock ${ARGN}
                          -P ${SRC_DIR}/cmake/AddAnagramMetadata.cmake
                  RESULT_VARIABLE _r OUTPUT_QUIET ERROR_QUIET)
  set(${_rc} ${_r} PARENT_SCOPE)
endfunction()

make_bundle(noinstr "${_sample}" _dir)
run_meta_with("${_dir}" _rc)
file(READ "${_dir}/Plugin_dsp.ttl" _t)
expect_ok("${_rc}" "succeeds without INSTRUMENT")
expect_not_contains("${_t}" "betterSuitedFor" "no dg:betterSuitedFor without INSTRUMENT")
expect_contains("${_t}" "a lv2:UtilityPlugin, dg:UtilityBlock, lv2:Plugin" "category still added without INSTRUMENT")
expect_contains("${_t}" "lv2:minimum -24.0 ;" "decimal ranges still written without INSTRUMENT")

# --- guitar
make_bundle(guitar "${_sample}" _dir)
run_meta_with("${_dir}" _rc -DINSTRUMENT=guitar)
file(READ "${_dir}/Plugin_dsp.ttl" _t)
expect_ok("${_rc}" "succeeds with INSTRUMENT=guitar")
expect_contains("${_t}" "dg:abbreviation \"MFY\" ;\n    dg:betterSuitedFor dg:guitar ;" "guitar added after the abbreviation")

# --- an incremental build that changes or drops the instrument (TTL not regenerated) never keeps the old one
make_bundle(switch "${_sample}" _dir)
run_meta_with("${_dir}" _rc -DINSTRUMENT=bass)
run_meta_with("${_dir}" _rc -DINSTRUMENT=guitar)
file(READ "${_dir}/Plugin_dsp.ttl" _t)
count_of("${_t}" "dg:betterSuitedFor" _n)
expect_equal("${_n}" "1" "bass -> guitar leaves exactly one dg:betterSuitedFor")
expect_contains("${_t}" "dg:betterSuitedFor dg:guitar ;" "bass -> guitar ends on guitar")
run_meta_with("${_dir}" _rc)
file(READ "${_dir}/Plugin_dsp.ttl" _t)
expect_ok("${_rc}" "dropping INSTRUMENT on an already patched file succeeds")
expect_not_contains("${_t}" "betterSuitedFor" "dropping INSTRUMENT removes the old dg:betterSuitedFor")

# --- edge: anything but bass or guitar fails the build
make_bundle(badinstr "${_sample}" _dir)
run_meta_with("${_dir}" _rc -DINSTRUMENT=drums)
expect_fail("${_rc}" "fails with INSTRUMENT=drums")
run_meta_with("${_dir}" _rc -DINSTRUMENT=Bass)
expect_fail("${_rc}" "fails with INSTRUMENT=Bass (values are lower case)")
foreach(_false_like OFF FALSE 0 NOTFOUND)
  run_meta_with("${_dir}" _rc -DINSTRUMENT=${_false_like})
  expect_fail("${_rc}" "fails with INSTRUMENT=${_false_like} (false-like values are not 'no instrument')")
endforeach()
run_meta_with("${_dir}" _rc "-DINSTRUMENT=")
expect_fail("${_rc}" "fails with an empty INSTRUMENT")
file(READ "${_dir}/Plugin_dsp.ttl" _t)
expect_equal("${_t}" "${_sample}" "a failed run leaves the file untouched")

message("TTL patch tests: ${_checks} checks, ${_failures} failed")
if(_failures GREATER 0)
  message(FATAL_ERROR "TTL patch tests failed")
endif()
