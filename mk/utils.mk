# Utility tasks.
#
# Target: check-tools. Verifies the CLI tools the task sets shell out to are
# installed. Prints ✓ or ✗ per tool, checks and reports ALL of them, and exits 1 if
# any are missing. The loop lives in bin/check-tools.sh: Make runs each recipe line
# in its own shell, so a loop that accumulates a result needs one shell.
#
# TOOLS is the space-separated list to check. The default is every external CLI the
# task sets in this library invoke. Override it to check what a given repository
# needs, on the command line or in the including Makefile:
#   make check-tools TOOLS="uv ruff"
#
# The default set, by the set that needs it:
#   git.mk    git, pre-commit
#   make.mk   git

_UTILS_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

TOOLS ?= git pre-commit

.PHONY: check-tools help-targets help-examples

# Contribute this set's lines to the including Makefile's combined help.
help-targets::
	@echo "  check-tools [TOOLS=<list>]    - Verify required CLI tools are installed"

help-examples::
	@echo "  make check-tools"

## check-tools: Check required CLI tools are installed (✓ / ✗ per tool; exits 1 if any are missing)
check-tools:
	@echo "Checking required tools..."
	@bash "$(_UTILS_MK_DIR)bin/check-tools.sh" $(TOOLS)
