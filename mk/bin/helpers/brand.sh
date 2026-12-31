#!/usr/bin/env bash
# Console output helpers shared by the task sets and their scripts. Source it:
#
#   source "<this dir>/brand.sh"
#   info "Working..."
#   success "Done"
#
# success (✓ green), warn (! amber) and info (• blue) print to stdout. error (✗ red)
# prints to stderr, so it does not pollute piped stdout. Works with bash 3.2+ (the
# macOS default). Colour is off when the stream is not a terminal or NO_COLOR is set,
# so piped and CI output stays plain.

# Colour is decided once per stream, when this file is sourced: the glyph is painted
# inside $(...), where stdout is a pipe, so testing -t there would always say "no
# terminal". The number is the file descriptor (1 stdout, 2 stderr).
_BRAND_COLOR_1=0
_BRAND_COLOR_2=0
if [ -z "${NO_COLOR:-}" ]; then
  [ -t 1 ] && _BRAND_COLOR_1=1
  [ -t 2 ] && _BRAND_COLOR_2=1
fi

# _brand_mark <fd> <ANSI colour code> <glyph> -> the glyph, coloured when enabled on that fd.
_brand_mark() {
  local enabled="_BRAND_COLOR_$1"
  if [ "${!enabled}" = 1 ]; then
    printf '\033[%sm%s\033[0m' "$2" "$3"
  else
    printf '%s' "$3"
  fi
}

success() { printf '%s %s\n' "$(_brand_mark 1 32 '✓')" "$*"; }
warn()    { printf '%s %s\n' "$(_brand_mark 1 33 '!')" "$*"; }
info()    { printf '%s %s\n' "$(_brand_mark 1 34 '•')" "$*"; }
error()   { printf '%s %s\n' "$(_brand_mark 2 '1;31' '✗')" "$*" >&2; }
