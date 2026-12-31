"""Tests for the output helpers (mk/brand.mk and mk/bin/helpers/brand.sh)."""

import os
import pty
import subprocess

from conftest import MK_DIR, clean_env, make, mkfile

BRAND_SH = MK_DIR / "bin" / "helpers" / "brand.sh"
ALL_FOUR = f'source "{BRAND_SH}"; success fine; warn careful; info fyi; error broken'


def test_only_errors_go_to_stderr():
    result = subprocess.run(["bash", "-c", ALL_FOUR], capture_output=True, text=True, env=clean_env())

    assert result.stdout == "✓ fine\n! careful\n• fyi\n"
    assert result.stderr == "✗ broken\n"


def test_piped_output_is_plain():
    result = subprocess.run(["bash", "-c", ALL_FOUR], capture_output=True, text=True, env=clean_env())

    assert "\033" not in result.stdout + result.stderr


def _on_a_terminal(*, no_color: bool) -> str:
    """Output of all four helpers with stdout and stderr attached to a terminal."""
    env = clean_env()
    env.pop("NO_COLOR", None)
    if no_color:
        env["NO_COLOR"] = "1"
    controller, terminal = pty.openpty()
    process = subprocess.Popen(["bash", "-c", ALL_FOUR], stdout=terminal, stderr=terminal, env=env)
    # Close this side's copy first, then read until the child's end closes: output
    # still buffered when the last copy closes is lost on macOS.
    os.close(terminal)
    output = b""
    while True:
        try:
            chunk = os.read(controller, 4096)
        except OSError:  # Linux raises once the other end is closed
            break
        if not chunk:
            break
        output += chunk
    os.close(controller)
    assert process.wait() == 0
    return output.decode()


def test_terminal_output_is_coloured():
    output = _on_a_terminal(no_color=False)

    assert "\033[32m✓\033[0m fine" in output
    assert "\033[1;31m✗\033[0m broken" in output


def test_no_color_turns_colour_off_on_a_terminal():
    output = _on_a_terminal(no_color=True)

    assert "✓ fine" in output
    assert "\033" not in output


def test_macros_print_from_a_recipe(consumer):
    directory = consumer("brand", extra="t:\n\t@$(call _success,built $(NAME))\n\t@$(call _error,broke it); exit 1\n")

    result = make("t", "NAME=thing", cwd=directory)

    assert result.returncode == 2, result.stdout
    assert "✓ built thing" in result.stdout
    assert "✗ broke it" in result.stdout


def test_including_brand_twice_is_harmless(consumer):
    include = f"include {mkfile('brand')}\n"
    directory = consumer("brand", extra=include + "t:\n\t@$(call _info,once)\n")

    result = make("t", cwd=directory)

    assert result.returncode == 0, result.stdout
    assert result.stdout == "• once\n"
