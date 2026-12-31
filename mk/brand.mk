# Output macros shared by the task sets.
#
# Include this from a set through the set's own captured directory, so the path
# resolves wherever the library is checked out:
#
#   _FOO_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
#   include $(_FOO_MK_DIR)brand.mk
#
# Then, inside a recipe line (or another macro), print a message:
#
#   $(call _error,foo: BAR is required); exit 1
#   @$(call _success,uploaded $(FILE))
#
# Each macro runs bash, sources bin/helpers/brand.sh and calls the matching
# function: success (✓ green), warn (! amber), info (• blue), error (✗ red, to
# stderr). Colour is off when output is not a terminal or NO_COLOR is set.
#
# Make runs every recipe line in its own shell, so the helpers cannot be sourced
# once and reused across lines. Hence one bash per message, at negligible cost.
#
# The message is passed inside double quotes, so it must not contain an unescaped
# `"`, or a `$` that the calling shell should not expand. Variable names, targets
# and ordinary paths are fine. Avoid bare commas in a message too: `$(call ...)`
# splits its arguments on them.
#
# Included at most once, however many sets pull it in.

ifndef _BRAND_MK_LOADED
_BRAND_MK_LOADED := 1

# Captured immediately (:=) so it resolves to THIS file's directory, not whatever
# file was read last when a recipe later expands it.
_BRAND_SH := $(dir $(lastword $(MAKEFILE_LIST)))bin/helpers/brand.sh

_brand = bash -c 'source "$(_BRAND_SH)"; $$0 "$$1"' $(1) "$(2)"
_success = $(call _brand,success,$(1))
_warn    = $(call _brand,warn,$(1))
_info    = $(call _brand,info,$(1))
_error   = $(call _brand,error,$(1))

endif
