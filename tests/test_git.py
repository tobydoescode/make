"""Tests for the git set (git-clone-init).

git-clone-init works on the consuming repo (make's cwd), so it runs for real against
throwaway git repositories. In order it: checks every registered submodule is
initialised, installs the pre-commit hook if the repo has a config, and sets
commit.template if a template file exists and none is configured. A stub
`pre-commit` on PATH stands in for the real one: the tests assert it is called, not
what it does.
"""

import os
import subprocess

import pytest

from conftest import MAKE, clean_env, git, make, mkfile, path_with_only, targets


@pytest.fixture
def repo(tmp_path):
    """A git repository, with one commit, whose Makefile includes the git set."""
    directory = tmp_path / "repo"
    directory.mkdir()
    git("init", "-q", cwd=directory)
    (directory / "Makefile").write_text(f"include {mkfile('git')}\n")
    # `git submodule add` refuses to work on a branch with no commits.
    git("commit", "-q", "--allow-empty", "-m", "init", cwd=directory)
    return directory


@pytest.fixture
def with_stub_precommit(tmp_path):
    """An environment whose PATH starts with a `pre-commit` that only reports its arguments."""
    directory = tmp_path / "stub"
    directory.mkdir()
    stub = directory / "pre-commit"
    stub.write_text('#!/usr/bin/env bash\necho "[stub pre-commit] $*"\n')
    stub.chmod(0o755)
    return clean_env(PATH=f"{directory}:{os.environ['PATH']}")


def add_submodule(repo, tmp_path):
    """Add and commit a submodule at `vendored`, cloned from a local repository."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git("init", "-q", cwd=origin)
    (origin / "file").write_text("hi\n")
    git("add", ".", cwd=origin)
    git("commit", "-q", "-m", "add file", cwd=origin)
    git("submodule", "add", "-q", str(origin), "vendored", cwd=repo)
    git("commit", "-q", "-m", "add submodule", cwd=repo)


def run(repo, env=None):
    return make("git-clone-init", cwd=repo, env=env)


# --- step 1: submodules ---


def test_passes_when_no_submodules(repo):
    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert "nothing to check" in result.stdout


def test_fails_when_a_submodule_is_not_initialised(repo, tmp_path):
    add_submodule(repo, tmp_path)
    # What a fresh clone made without --recurse-submodules looks like.
    subprocess.run(
        ["git", "submodule", "deinit", "-q", "-f", "vendored"], cwd=repo, env=clean_env(), check=True
    )

    result = run(repo)

    assert result.returncode == 2, result.stdout
    assert "not initialised" in result.stdout
    assert "git submodule update --init --recursive" in result.stdout
    # It stops at step 1: the later steps must not have run.
    assert "commit.template" not in result.stdout


def test_passes_when_submodules_are_initialised(repo, tmp_path):
    add_submodule(repo, tmp_path)

    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert "all submodules initialised" in result.stdout


# --- step 2: pre-commit ---


def test_installs_the_hook_when_config_and_pre_commit_exist(repo, with_stub_precommit):
    (repo / ".pre-commit-config.yaml").write_text("repos: []\n")

    result = run(repo, env=with_stub_precommit)

    assert result.returncode == 0, result.stdout
    assert "[stub pre-commit] install" in result.stdout


def test_fails_when_config_exists_but_pre_commit_is_missing(repo, tmp_path):
    (repo / ".pre-commit-config.yaml").write_text("repos: []\n")
    tools = (MAKE, "git", "bash", "sh", "env", "grep", "sed")
    env = clean_env(PATH=path_with_only(tmp_path / "bin", *tools))

    result = run(repo, env=env)

    assert result.returncode == 2, result.stdout
    assert "'pre-commit' is not installed" in result.stdout


def test_skips_pre_commit_when_there_is_no_config(repo, with_stub_precommit):
    result = run(repo, env=with_stub_precommit)

    assert result.returncode == 0, result.stdout
    assert "skipping pre-commit install" in result.stdout
    assert "[stub pre-commit]" not in result.stdout


def test_config_file_name_can_be_overridden(repo, with_stub_precommit):
    (repo / "hooks.yaml").write_text("repos: []\n")

    result = make("git-clone-init", "PRECOMMIT_CONFIG=hooks.yaml", cwd=repo, env=with_stub_precommit)

    assert "[stub pre-commit] install" in result.stdout


# --- step 3: commit template ---


def test_sets_the_commit_template_when_the_file_exists(repo):
    (repo / ".gitmessage").write_text("# template\n")

    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert git("config", "--get", "commit.template", cwd=repo) == ".gitmessage"


def test_running_twice_changes_nothing(repo):
    (repo / ".gitmessage").write_text("# template\n")
    run(repo)

    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert "already set (.gitmessage)" in result.stdout
    assert git("config", "--get-all", "commit.template", cwd=repo) == ".gitmessage"


def test_leaves_an_existing_template_alone(repo):
    (repo / ".gitmessage").write_text("# template\n")
    git("config", "commit.template", "mine.txt", cwd=repo)

    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert git("config", "--get", "commit.template", cwd=repo) == "mine.txt"


def test_skips_the_template_when_there_is_no_file(repo):
    result = run(repo)

    assert result.returncode == 0, result.stdout
    assert "skipping commit.template" in result.stdout
    assert "commit.template" not in git("config", "--local", "--list", cwd=repo)


def test_inventory(consumer):
    assert targets(consumer("git"), "git-") == {"git-clone-init"}
