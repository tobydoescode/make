#!/usr/bin/env bash
# Verify every git submodule in the consuming repo has been pulled down.
#
# `git submodule status --recursive` prints one line per submodule. A leading '-'
# means that submodule is registered but not initialised: its working tree is empty.
# Any such line fails the check and prints the command that fixes it. A repo with no
# submodules prints nothing, so it passes.
set -euo pipefail

# success, warn, info, error (shared with the .mk sets).
_brand_dir="${BASH_SOURCE[0]%/*}"
[ "$_brand_dir" = "${BASH_SOURCE[0]}" ] && _brand_dir=.
# shellcheck source=helpers/brand.sh
source "$_brand_dir/helpers/brand.sh"

# Runs in the consumer's cwd: make is invoked from the repo root.
status=$(git submodule status --recursive 2>/dev/null || true)

if [ -z "$status" ]; then
  echo "  no submodules registered, nothing to check"
  exit 0
fi

missing=$(printf '%s\n' "$status" | grep '^-' || true)
if [ -n "$missing" ]; then
  error "some submodules are not initialised:"
  printf '%s\n' "$missing" | sed 's/^-/    /; s/^/  /'
  echo "  run: git submodule update --init --recursive"
  exit 1
fi

success "all submodules initialised"
