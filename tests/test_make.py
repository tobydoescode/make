"""Tests for the make set (makefile-update).

makefile-update moves the library's own checkout when it is vendored as a git
submodule, then stages the new pointer in the repository that vendors it. The tests
build that layout for real: a copy of this library is published to a local
repository with two tagged versions, and a consumer adds it as a submodule at .make.
"""

import shutil

import pytest

from conftest import MK_DIR, git, make, targets


@pytest.fixture
def vendored(tmp_path):
    """A consumer repo with this library as a submodule at .make, pinned to v1.0.0.

    The published library has v1.0.0, then v1.1.0, then one untagged commit on main.
    Returns (consumer directory, {name: commit}).
    """
    library = tmp_path / "library"
    library.mkdir()
    git("init", "-q", cwd=library)
    shutil.copytree(MK_DIR, library / "mk")
    commits = {}
    for name in ("v1.0.0", "v1.1.0", "latest"):
        (library / "VERSION").write_text(f"{name}\n")
        git("add", ".", cwd=library)
        git("commit", "-q", "-m", name, cwd=library)
        commits[name] = git("rev-parse", "HEAD", cwd=library)
        if name != "latest":
            git("tag", name, cwd=library)

    consumer = tmp_path / "consumer"
    consumer.mkdir()
    git("init", "-q", cwd=consumer)
    (consumer / "Makefile").write_text("include .make/mk/make.mk\n")
    git("submodule", "add", "-q", str(library), ".make", cwd=consumer)
    git("checkout", "-q", "v1.0.0", cwd=consumer / ".make")
    git("add", ".", cwd=consumer)
    git("commit", "-q", "-m", "vendor the library at v1.0.0", cwd=consumer)
    return consumer, commits


def staged(consumer):
    return git("diff", "--cached", "--name-only", cwd=consumer).split()


def recorded_tag(consumer):
    """The `branch` .gitmodules records for the submodule, or "" when it records none."""
    listing = git("config", "-f", ".gitmodules", "--list", cwd=consumer)
    values = dict(line.split("=", 1) for line in listing.splitlines())
    return values.get("submodule..make.branch", "")


def test_ref_checks_out_that_version_and_stages_the_pointer(vendored):
    consumer, commits = vendored

    result = make("makefile-update", "REF=v1.1.0", cwd=consumer)

    assert result.returncode == 0, result.stdout
    assert git("rev-parse", "HEAD", cwd=consumer / ".make") == commits["v1.1.0"]
    assert staged(consumer) == [".gitmodules", ".make"]
    assert "review and commit it" in result.stdout


def test_a_tag_is_recorded_in_gitmodules_for_renovate_to_follow(vendored):
    # Renovate follows release tags for a submodule only when .gitmodules names the
    # current tag as its branch.
    consumer, _ = vendored
    assert recorded_tag(consumer) == ""

    make("makefile-update", "REF=v1.1.0", cwd=consumer)

    assert recorded_tag(consumer) == "v1.1.0"


def test_a_recorded_tag_is_replaced_by_the_new_one(vendored):
    consumer, _ = vendored
    make("makefile-update", "REF=v1.0.0", cwd=consumer)
    assert recorded_tag(consumer) == "v1.0.0"

    make("makefile-update", "REF=v1.1.0", cwd=consumer)

    assert recorded_tag(consumer) == "v1.1.0"


def test_a_ref_that_is_not_a_tag_leaves_gitmodules_alone(vendored):
    consumer, commits = vendored

    result = make("makefile-update", f"REF={commits['latest']}", cwd=consumer)

    assert result.returncode == 0, result.stdout
    assert git("rev-parse", "HEAD", cwd=consumer / ".make") == commits["latest"]
    assert recorded_tag(consumer) == ""
    assert staged(consumer) == [".make"]


def test_without_ref_moves_to_the_tip_of_the_default_branch(vendored):
    consumer, commits = vendored

    result = make("makefile-update", cwd=consumer)

    assert result.returncode == 0, result.stdout
    assert "no REF given" in result.stdout
    assert git("rev-parse", "HEAD", cwd=consumer / ".make") == commits["latest"]
    assert staged(consumer) == [".make"]
    assert recorded_tag(consumer) == ""


def test_nothing_is_committed_for_the_consumer(vendored):
    consumer, _ = vendored
    before = git("rev-parse", "HEAD", cwd=consumer)

    make("makefile-update", "REF=v1.1.0", cwd=consumer)

    assert git("rev-parse", "HEAD", cwd=consumer) == before


def test_unknown_ref_fails_and_stages_nothing(vendored):
    consumer, commits = vendored

    result = make("makefile-update", "REF=v9.9.9", cwd=consumer)

    assert result.returncode == 2, result.stdout
    assert git("rev-parse", "HEAD", cwd=consumer / ".make") == commits["v1.0.0"]
    assert staged(consumer) == []
    assert recorded_tag(consumer) == ""


def test_picks_up_versions_published_after_the_submodule_was_added(vendored, tmp_path):
    consumer, _ = vendored
    library = tmp_path / "library"
    (library / "VERSION").write_text("v2.0.0\n")
    git("commit", "-q", "-a", "-m", "v2.0.0", cwd=library)
    git("tag", "v2.0.0", cwd=library)

    result = make("makefile-update", "REF=v2.0.0", cwd=consumer)

    assert result.returncode == 0, result.stdout
    assert (consumer / ".make" / "VERSION").read_text() == "v2.0.0\n"


def test_inventory(consumer):
    assert targets(consumer("make"), "makefile-") == {"makefile-update"}
