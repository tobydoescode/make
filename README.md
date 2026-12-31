# make

Shared Make task sets. A repository vendors this one as a git submodule and includes the sets
it needs, so common tasks are written once and behave the same everywhere.

## Task sets

| Set | Targets | What it does |
| --- | --- | --- |
| [`mk/git.mk`](mk/git.mk) | `git-clone-init` | One-time setup for a fresh clone: checks submodules are initialised, installs the pre-commit hook, sets the commit message template. |
| [`mk/utils.mk`](mk/utils.mk) | `check-tools` | Reports which of the required command line tools are installed and fails if any are missing. |
| [`mk/make.mk`](mk/make.mk) | `makefile-update` | Moves the vendored copy of this library to a new version and stages the change. |
| [`mk/brand.mk`](mk/brand.mk) | none | Output macros (`_success`, `_warn`, `_info`, `_error`) the other sets use. Include it to use them in your own recipes. |

## Adding it to a repository

Vendor the library as a submodule at `.make`:

```bash
git submodule add https://github.com/tobydoescode/make .make
git -C .make checkout v0.2.0                    # pin to a release
git submodule set-branch --branch v0.2.0 .make  # record the tag, for Renovate
git add .gitmodules .make
git commit -m "chore: vendor the make library"
```

The third command writes `branch = v0.2.0` into `.gitmodules`. Renovate follows release tags
for a submodule only when the current tag is recorded there; without it, Renovate follows the
tip of the default branch and proposes every commit. Its submodule manager is off by default:
the `default` preset in
[tobydoescode/renovate-config](https://github.com/tobydoescode/renovate-config) turns it on.

With a tag recorded, `git submodule update --remote` no longer works for this submodule,
because git expects a branch there. Use `make makefile-update` instead.

In an existing clone of a repository that already vendors it:

```bash
git submodule update --init --recursive
```

## Including the sets

Include the sets you want from the repository's `Makefile`:

```make
.DEFAULT_GOAL := help
.PHONY: help

# Header first: double-colon rules run in the order they appear.
help-targets::
	@echo "Targets:"

include .make/mk/git.mk
include .make/mk/make.mk
include .make/mk/utils.mk

help: help-targets help-examples
```

Every set adds its own lines to `help-targets` and `help-examples`, so `make help` lists
whatever is included, in include order. Add your own targets to the list the same way:

```make
help-targets::
	@echo "  build                         - Build the project"
```

Target names carry their set's prefix (`git-`, `makefile-`), so they do not collide with a
repository's own targets.

## The sets

### git.mk

`make git-clone-init` runs in the repository that includes it. Every step is guarded, so it is
safe to run again:

1. Fails if any registered submodule is not initialised, and prints the command that fixes it.
2. Runs `pre-commit install` if the repository has a pre-commit config. Fails if the config
   exists but `pre-commit` is not installed.
3. Sets `commit.template` to the message template if the file exists and no template is set.

| Variable | Default | Meaning |
| --- | --- | --- |
| `PRECOMMIT_CONFIG` | `.pre-commit-config.yaml` | The pre-commit config to look for. |
| `GITMESSAGE` | `.gitmessage` | The commit message template. |

### utils.mk

`make check-tools` prints a tick or a cross for each tool, checks all of them, and fails if any
are missing.

| Variable | Default | Meaning |
| --- | --- | --- |
| `TOOLS` | `git pre-commit` | The tools to check. The default is what the sets in this library call. |

Set `TOOLS` in the including `Makefile` to check what that repository needs, or on the command
line: `make check-tools TOOLS="uv ruff"`.

### make.mk

`make makefile-update` fetches the library's remote, checks out a new version in the submodule
and stages the new pointer in the repository that vendors it. It commits nothing: review the
staged change and commit it yourself.

When `REF` is a tag, the tag is also recorded in `.gitmodules` and that file is staged too, so
the recorded tag and the checkout never disagree. Any other `REF`, and no `REF`, leave
`.gitmodules` alone.

| Variable | Default | Meaning |
| --- | --- | --- |
| `REF` | none | The tag, branch or commit to check out. Without it, the tip of the default branch. |

```bash
make makefile-update REF=v0.2.0
git commit -m "chore: update the make library to v0.2.0"
```

### brand.mk

No targets. After `include .make/mk/brand.mk`, a recipe can print in the same style as the
sets:

```make
deploy:
	@$(call _info,deploying $(NAME))
	@$(call _success,deployed $(NAME))
```

`_success`, `_warn` and `_info` print to stdout and `_error` to stderr. Output is coloured only
on a terminal, and never when `NO_COLOR` is set. A message must not contain a bare comma or an
unescaped double quote.

## Requirements

- GNU Make 3.81 or later. The Make that ships with macOS works.
- bash 3.2 or later, and git 2.22 or later.
- `pre-commit`, only for `git-clone-init` in a repository that has a pre-commit config.

## Development

```bash
make git-clone-init   # once per clone: installs the hooks and the commit template
make test             # runs the test suite
```

The tests run the real `make` against throwaway repositories, so they need `make`, `git` and
`bash`, and [uv](https://docs.astral.sh/uv/) to run pytest. To run them against another Make:

```bash
MAKE_BIN=gmake uv run --locked pytest
```

This repository's own `Makefile` includes the `git` and `utils` sets, so it uses the library on
itself. The hooks come from
[tobydoescode/pre-commit-config](https://github.com/tobydoescode/pre-commit-config) and the
Renovate policy from
[tobydoescode/renovate-config](https://github.com/tobydoescode/renovate-config).

## Releases

Every push to `main` runs the tests and then
[semantic-release](https://semantic-release.gitbook.io/), which reads the commit messages since
the last tag and decides the next version:

- `fix:` or `perf:` gives a patch release (`v0.1.0` to `v0.1.1`)
- `feat:` gives a minor release (`v0.1.0` to `v0.2.0`)
- a `!` after the type or a `BREAKING CHANGE:` footer gives a major release (`v0.1.0` to
  `v1.0.0`)
- other types (`docs:`, `test:`, `chore:`, `ci:`) give no release

A change to what a task set does must therefore be a `fix:` or a `feat:`, or repositories that
pin a release never see it. The `v0.0.0` tag on the first commit is the baseline that makes the
first release `v0.1.0`.
