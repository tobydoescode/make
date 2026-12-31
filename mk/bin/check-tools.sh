#!/usr/bin/env bash
# Check that each required CLI tool is installed. Prints a tick and "installed" for
# each tool found and a cross and "NOT installed" for each one missing. Every tool is
# checked and reported before exiting. Exits 1 if any are missing.
#
# Args: the tool names to check, e.g.
#   check-tools.sh git pre-commit uv
set -uo pipefail # NOT -e: a missing tool must not abort the loop

# success, warn, info, error (shared with the .mk sets).
_brand_dir="${BASH_SOURCE[0]%/*}"
[ "$_brand_dir" = "${BASH_SOURCE[0]}" ] && _brand_dir=.
# shellcheck source=helpers/brand.sh
source "$_brand_dir/helpers/brand.sh"

if [ "$#" -eq 0 ]; then
  echo "check-tools: no tools to check"
  exit 0
fi

missing=0
for tool in "$@"; do
  if command -v "$tool" >/dev/null 2>&1; then
    success "$tool installed"
  else
    error "$tool NOT installed"
    missing=1
  fi
done

if [ "$missing" -ne 0 ]; then
  echo "check-tools: one or more required tools are missing"
  exit 1
fi
success "all required tools installed"
