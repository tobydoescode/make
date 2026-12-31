"""Shared helpers for the tests of the task sets under mk/.

Tests run the real ``make`` binary as a subprocess. A consumer includes a set from
wherever the library is checked out, so a test writes a small Makefile in a
temporary directory whose ``include`` points at the real ``mk/<set>.mk`` here. That
mirrors a consumer's ``include .make/mk/<set>.mk`` and proves the helper scripts are
found through ``$(dir $(lastword $(MAKEFILE_LIST)))``.

A recipe that exits 1 makes GNU Make exit 2 (``make: *** [target] Error 1``), so a
failing target is asserted as return code 2.

Set ``MAKE_BIN`` to run the suite against another Make, e.g. ``MAKE_BIN=gmake``.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MK_DIR = REPO_ROOT / "mk"
MAKE = os.environ.get("MAKE_BIN", "make")

# Variables an outer `make test` exports. Left in place they would change how the
# makes under test behave.
_MAKE_VARS = ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "MAKEOVERRIDES")


def mkfile(task_set: str) -> Path:
    """Path to a set's .mk file, e.g. mkfile("git")."""
    return MK_DIR / f"{task_set}.mk"


def clean_env(**extra: str) -> dict:
    """The environment for make and git under test.

    Hides the developer's and the machine's git config (a global commit.template or
    hooks path would change the results), gives git an identity to commit with, and
    allows the file protocol so a submodule can be added from a local path.
    """
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in _MAKE_VARS and not key.startswith("GIT_")
    }
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="Test",
        GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="Test",
        GIT_COMMITTER_EMAIL="test@example.invalid",
        GIT_CONFIG_COUNT="2",
        GIT_CONFIG_KEY_0="protocol.file.allow",
        GIT_CONFIG_VALUE_0="always",
        GIT_CONFIG_KEY_1="init.defaultBranch",
        GIT_CONFIG_VALUE_1="main",
    )
    env.update(extra)
    return env


def path_with_only(directory: Path, *tools: str, stubs: tuple = ()) -> str:
    """A PATH holding symlinks to exactly `tools`, plus a do-nothing stub per name in `stubs`."""
    directory.mkdir()
    for tool in tools:
        found = shutil.which(tool)
        if found:
            (directory / tool).symlink_to(found)
    for name in stubs:
        stub = directory / name
        stub.write_text("#!/usr/bin/env bash\nexit 0\n")
        stub.chmod(0o755)
    return str(directory)


def git(*args: str, cwd: Path) -> str:
    """Run git in `cwd` with the test environment and return its stdout."""
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=clean_env(), check=True, stdout=subprocess.PIPE, text=True
    )
    return result.stdout.strip()


def make(*args: str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run make in `cwd`, with stderr folded into stdout."""
    return subprocess.run(
        [MAKE, *args],
        cwd=cwd,
        env=env if env is not None else clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def targets(directory: Path, prefix: str) -> set:
    """Names of the targets starting with `prefix` that the Makefile in `directory` defines.

    `make -p` dumps the environment too, and a multi-line variable can contain lines
    that look like rules, so only PATH is passed.
    """
    result = make("-pRrq", cwd=directory, env={"PATH": os.environ.get("PATH", "")})
    return {
        line.split(":", 1)[0]
        for line in result.stdout.splitlines()
        if line.startswith(prefix) and ":" in line and not line.startswith("#")
    }


@pytest.fixture
def consumer(tmp_path):
    """Return a callable that writes a Makefile including the named sets and returns its directory."""

    def _consumer(*task_sets: str, extra: str = "") -> Path:
        directory = tmp_path / "consumer"
        directory.mkdir(exist_ok=True)
        includes = "".join(f"include {mkfile(task_set)}\n" for task_set in task_sets)
        (directory / "Makefile").write_text(includes + extra)
        return directory

    return _consumer
