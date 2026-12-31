# This repository's own Makefile. It is not one of the task sets under mk/: it runs
# the test suite that proves those sets behave, and uses two of them on itself.
# Consumers never include it. They include mk/<set>.mk.
#
# Works with GNU Make 3.81 (the macOS default).

UV ?= uv

.DEFAULT_GOAL := help
.PHONY: help test

# Headers first: double-colon rules run in the order they appear.
help-targets::
	@echo "Targets:"
	@echo "  test                          - Run the test suite for the task sets"

help-examples::
	@echo ""
	@echo "Examples:"

include mk/git.mk
include mk/utils.mk

help: help-targets help-examples

## test: Run the test suite for the task sets
test:
	$(UV) run --locked pytest
