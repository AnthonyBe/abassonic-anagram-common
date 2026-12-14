# Turns a binary file into a C++ header with a byte array, so the desktop UI can carry its fonts
# inside the plugin binary.
#
# Usage: embed_file(<input> <output.hpp> <symbol>)

function(embed_file INPUT OUTPUT SYMBOL)
  file(READ "${INPUT}" _hex HEX)
  string(LENGTH "${_hex}" _len)
  math(EXPR _bytes "${_len} / 2")
  string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," _arr "${_hex}")
  # line breaks every 32 bytes keep compilers and editors happy
  string(REGEX REPLACE "((0x[0-9a-f][0-9a-f],){32})" "\\1\n    " _arr "${_arr}")
  file(WRITE "${OUTPUT}"
    "// Generated from ${INPUT} by EmbedFile.cmake (abassonic-anagram-common). Do not edit.\n"
    "#pragma once\n"
    "static const unsigned char ${SYMBOL}[] = {\n    ${_arr}\n};\n"
    "static const unsigned int ${SYMBOL}_size = ${_bytes};\n")
endfunction()
