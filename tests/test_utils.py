"""Tests for the utils set (check-tools).

check-tools runs for real against a controlled PATH, so which tools are present is
fixed by the test: a temporary directory of symlinks and stubs is the ONLY thing on
PATH.
"""

from conftest import MAKE, clean_env, make, path_with_only, targets

# What make and the helper script themselves need.
ESSENTIAL = (MAKE, "bash", "sh", "env")


def test_all_present_exits_zero(tmp_path, consumer):
    env = clean_env(PATH=path_with_only(tmp_path / "bin", *ESSENTIAL, stubs=("alpha", "beta")))

    result = make("check-tools", "TOOLS=alpha beta", cwd=consumer("utils"), env=env)

    assert result.returncode == 0, result.stdout
    assert "✓ alpha installed" in result.stdout
    assert "✓ beta installed" in result.stdout
    assert "all required tools installed" in result.stdout


def test_missing_tool_fails_but_every_tool_is_checked(tmp_path, consumer):
    # beta is missing and sits between two present tools: gamma must still be reported.
    env = clean_env(PATH=path_with_only(tmp_path / "bin", *ESSENTIAL, stubs=("alpha", "gamma")))

    result = make("check-tools", "TOOLS=alpha beta gamma", cwd=consumer("utils"), env=env)

    assert result.returncode == 2, result.stdout
    assert "✓ alpha installed" in result.stdout
    assert "✗ beta NOT installed" in result.stdout
    assert "✓ gamma installed" in result.stdout
    assert "one or more required tools are missing" in result.stdout


def test_all_missing_reports_each(tmp_path, consumer):
    env = clean_env(PATH=path_with_only(tmp_path / "bin", *ESSENTIAL))

    result = make("check-tools", "TOOLS=alpha beta", cwd=consumer("utils"), env=env)

    assert result.returncode == 2, result.stdout
    assert "✗ alpha NOT installed" in result.stdout
    assert "✗ beta NOT installed" in result.stdout


def test_default_tools_are_what_the_sets_need(consumer):
    # Read the compiled recipe instead of depending on what this machine has installed.
    result = make("-n", "check-tools", cwd=consumer("utils"))

    assert result.returncode == 0, result.stdout
    assert result.stdout.rstrip().endswith("check-tools.sh\" git pre-commit")


def test_including_makefile_can_set_its_own_tools(consumer):
    directory = consumer("utils", extra="")
    makefile = directory / "Makefile"
    makefile.write_text("TOOLS := uv ruff\n" + makefile.read_text())

    result = make("-n", "check-tools", cwd=directory)

    assert result.stdout.rstrip().endswith("check-tools.sh\" uv ruff")


def test_inventory(consumer):
    assert targets(consumer("utils"), "check-") == {"check-tools"}
