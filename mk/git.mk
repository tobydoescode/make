# Git tasks: the per-clone bootstrap.
#
# `git-clone-init` is the one-time setup a developer would otherwise do by hand in
# a fresh clone. It works on the consuming repo (make's cwd), not on this library,
# so it runs plain `git` and `pre-commit` in the current directory. Every step is
# guarded, so it is safe to re-run. It:
#   1. verifies every registered git submodule is initialised (bin/submodules-check.sh:
#      a leading '-' in `git submodule status --recursive` means missing). A repo with
#      no submodules passes.
#   2. runs `pre-commit install` if the repo has a .pre-commit-config.yaml. Skips if
#      there is none; fails if the config exists but `pre-commit` is not installed.
#   3. sets commit.template to .gitmessage if that file exists and no template is
#      configured yet.
#
# Overridable vars:
#   PRECOMMIT_CONFIG   pre-commit config file to look for (default: .pre-commit-config.yaml)
#   GITMESSAGE         commit message template file (default: .gitmessage)

# Directory of THIS .mk file, so the helper scripts resolve wherever the library is
# checked out. Captured at include time.
_GIT_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

# _success, _error and friends, shared with the other sets.
include $(_GIT_MK_DIR)brand.mk

PRECOMMIT_CONFIG ?= .pre-commit-config.yaml
GITMESSAGE       ?= .gitmessage

_check_tools = @bash "$(_GIT_MK_DIR)bin/check-tools.sh" $(1)

.PHONY: git-clone-init help-targets help-examples

# Contribute this set's lines to the including Makefile's combined help.
help-targets::
	@echo "  git-clone-init                - Per-clone setup (submodules, pre-commit, commit template)"

help-examples::
	@echo "  make git-clone-init"

## git-clone-init: Per-clone setup: check submodules, install the pre-commit hook (if configured), set commit.template (if present)
git-clone-init:
	$(call _check_tools,git)
	@bash "$(_GIT_MK_DIR)bin/submodules-check.sh"
	@if [ -f "$(PRECOMMIT_CONFIG)" ]; then \
		if command -v pre-commit >/dev/null 2>&1; then \
			echo "  installing pre-commit hook ($(PRECOMMIT_CONFIG))"; \
			pre-commit install; \
		else \
			$(call _error,$(PRECOMMIT_CONFIG) present but 'pre-commit' is not installed (brew install pre-commit)); \
			exit 1; \
		fi; \
	else \
		echo "  no $(PRECOMMIT_CONFIG), skipping pre-commit install"; \
	fi
	@if [ -f "$(GITMESSAGE)" ]; then \
		current=$$(git config --get commit.template 2>/dev/null || true); \
		if [ -z "$$current" ]; then \
			git config commit.template "$(GITMESSAGE)"; \
			$(call _success,set commit.template -> $(GITMESSAGE)); \
		else \
			echo "  commit.template already set ($$current), leaving as is"; \
		fi; \
	else \
		echo "  no $(GITMESSAGE), skipping commit.template"; \
	fi
	@$(call _success,git-clone-init done)
