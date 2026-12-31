"""Tests for the combined help every set contributes to."""

from conftest import make

HELP = "help: help-targets help-examples\n"


def test_every_included_set_adds_its_lines_in_include_order(consumer):
    result = make("help", cwd=consumer("git", "make", "utils", extra=HELP))

    assert result.returncode == 0, result.stdout
    lines = [line.split()[0] for line in result.stdout.splitlines()]
    assert lines == [
        "git-clone-init",
        "makefile-update",
        "check-tools",
        "make",  # the examples, in the same order
        "make",
        "make",
    ]
    assert "make makefile-update REF=" in result.stdout


def test_including_makefile_can_add_its_own_header_and_lines(consumer):
    header = 'help-targets::\n\t@echo "Targets:"\n\t@echo "  build   - Build it"\n'
    directory = consumer("utils", extra=HELP)
    makefile = directory / "Makefile"
    makefile.write_text(header + makefile.read_text())

    result = make("help", cwd=directory)

    assert result.stdout.splitlines()[:3] == [
        "Targets:",
        "  build   - Build it",
        "  check-tools [TOOLS=<list>]    - Verify required CLI tools are installed",
    ]
