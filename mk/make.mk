# Self-update task for this library when it is vendored as a git submodule.
#
# The one set that works on the library's own checkout instead of the consumer's
# files: it runs the git submodule steps a consumer would otherwise type by hand to
# move to a new version of the task sets.
#
# This .mk lives INSIDE the vendored submodule, so $(dir $(lastword
# $(MAKEFILE_LIST))) resolves into the submodule's own working tree, which is the
# directory `git -C` needs. The consumer's path to the submodule does not matter.
#
# Optional var:
#   REF   tag, branch or commit to check out (e.g. REF=v1.1.0). If unset, the
#         submodule moves to the tip of the remote's default branch: "latest".
#
# After the submodule's checkout moves, the new commit pointer is STAGED in the
# superproject (git add <submodule>), so the consumer only has to commit it.
# Nothing is committed for you: upgrading stays a deliberate, reviewable step.
#
# When REF is a tag it is also recorded as the submodule's `branch` in the
# superproject's .gitmodules, and that file is staged too. Renovate follows release
# tags for a submodule only when .gitmodules names the current tag this way. Any
# other REF, and no REF, leave .gitmodules alone.
#
# Usage from the consumer's repo root:
#   make makefile-update              # latest on the default branch
#   make makefile-update REF=v1.1.0   # pin to a released tag

# Directory of THIS .mk file (the mk/ directory inside the vendored submodule),
# captured at include time. The submodule's work tree root (the path the
# superproject registers, e.g. .make) is resolved at run time with
# `git rev-parse --show-toplevel` from here, however deep mk/ sits.
_MAKE_MK_DIR := $(patsubst %/,%,$(dir $(lastword $(MAKEFILE_LIST))))

# _success, _error and friends, shared with the other sets.
include $(_MAKE_MK_DIR)/brand.mk

_check_tools = @bash "$(_MAKE_MK_DIR)/bin/check-tools.sh" $(1)

.PHONY: makefile-update help-targets help-examples

# Contribute this set's lines to the including Makefile's combined help.
# Double-colon, so every included set's block accumulates in include order.
help-targets::
	@echo "  makefile-update [REF=<tag>]   - Move the make library submodule to a new version"

help-examples::
	@echo "  make makefile-update REF=v0.2.0"

## makefile-update: Fetch and check out a new version of the make library submodule (optional REF; default latest), then stage the pointer
makefile-update:
	$(call _check_tools,git)
	@set -e; \
	mkdir="$(_MAKE_MK_DIR)"; \
	sub=$$(git -C "$$mkdir" rev-parse --show-toplevel); \
	echo "----- updating make library submodule at $$sub"; \
	git -C "$$sub" fetch --tags --force --prune origin; \
	if [ -n "$(REF)" ]; then \
		echo "  checking out REF=$(REF)"; \
		git -C "$$sub" checkout --detach "$(REF)"; \
	else \
		branch=$$(git -C "$$sub" rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null || echo origin/HEAD); \
		echo "  no REF given, moving to latest ($$branch)"; \
		git -C "$$sub" checkout --detach "$$branch"; \
	fi; \
	newsha=$$(git -C "$$sub" rev-parse --short HEAD); \
	echo "  submodule now at $$newsha"; \
	super=$$(git -C "$$sub" rev-parse --show-superproject-working-tree 2>/dev/null); \
	if [ -n "$$super" ] && [ -n "$(REF)" ] && git -C "$$sub" rev-parse -q --verify "refs/tags/$(REF)" >/dev/null; then \
		echo "  recording tag $(REF) in .gitmodules"; \
		git -C "$$super" submodule set-branch --branch "$(REF)" -- "$${sub#$$super/}"; \
		git -C "$$super" add .gitmodules; \
	fi; \
	if [ -n "$$super" ] && git -C "$$super" add "$$sub" 2>/dev/null; then \
		$(call _success,staged the submodule pointer in $$super: review and commit it); \
	else \
		$(call _error,could not stage the submodule pointer: run git add on the submodule path from the superproject and commit); \
	fi
