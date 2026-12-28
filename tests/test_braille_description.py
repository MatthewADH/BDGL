"""Tests for nonvisual inspection of Unicode braille frames."""

from unicodedata import name

import pytest

from bdgl.graphics import describe_frame


def test_describe_blank_cell() -> None:
    assert describe_frame("\u2800") == "Cell 0: blank"


@pytest.mark.parametrize(
    ("character", "dot"),
    [
        ("\u2801", 1),
        ("\u2802", 2),
        ("\u2804", 3),
        ("\u2808", 4),
        ("\u2810", 5),
        ("\u2820", 6),
        ("\u2840", 7),
        ("\u2880", 8),
    ],
)
def test_describe_single_dot(character: str, dot: int) -> None:
    assert describe_frame(character) == f"Cell 0: dot {dot}"


def test_describe_multiple_dots() -> None:
    assert describe_frame("\u2809") == "Cell 0: dots 1, 4"


def test_describe_all_dots() -> None:
    assert describe_frame("\u28ff") == "Cell 0: dots 1, 2, 3, 4, 5, 6, 7, 8"


def test_describe_dots_in_numerical_order() -> None:
    assert describe_frame("\u28c9") == "Cell 0: dots 1, 4, 7, 8"


def test_describe_multiple_cells() -> None:
    braille = "\u2809\u2800\u2880\u28ff"

    expected = (
        "Cell 0: dots 1, 4\n"
        "Cell 1: blank\n"
        "Cell 2: dot 8\n"
        "Cell 3: dots 1, 2, 3, 4, 5, 6, 7, 8"
    )

    assert describe_frame(braille) == expected


def test_describe_preserves_leading_and_trailing_blanks() -> None:
    braille = "\u2800\u2801\u2800"

    expected = "Cell 0: blank\nCell 1: dot 1\nCell 2: blank"

    assert describe_frame(braille) == expected


def test_describe_preserves_duplicate_cells() -> None:
    braille = "\u2801" * 3

    expected = "Cell 0: dot 1\nCell 1: dot 1\nCell 2: dot 1"

    assert describe_frame(braille) == expected


def test_describe_18_cell_frame() -> None:
    braille = "\u2800" * 17 + "\u2880"

    lines = describe_frame(braille).splitlines()

    assert len(lines) == 18

    for index in range(17):
        assert lines[index] == f"Cell {index}: blank"

    assert lines[17] == "Cell 17: dot 8"


def test_describe_includes_codes() -> None:
    braille = "\u2809\u2800\u2880\u28ff"

    expected = (
        "Cell 0: dots 1, 4 (0x09, U+2809)\n"
        "Cell 1: blank (0x00, U+2800)\n"
        "Cell 2: dot 8 (0x80, U+2880)\n"
        "Cell 3: dots 1, 2, 3, 4, 5, 6, 7, 8 (0xFF, U+28FF)"
    )

    assert describe_frame(braille, include_codes=True) == expected


def test_describe_excludes_codes_by_default() -> None:
    braille = "\u2801"

    assert describe_frame(braille) == describe_frame(braille, include_codes=False)


def test_describe_has_no_trailing_newline() -> None:
    result = describe_frame("\u2801\u2802")

    assert not result.endswith("\n")


def test_describe_does_not_print(capsys: pytest.CaptureFixture[str]) -> None:
    describe_frame("\u2801\u2802")

    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err == ""


@pytest.mark.parametrize(
    "braille",
    [
        "",
        " ",
        "A",
        "\u27ff",
        "\u2900",
        "\u2801A",
        "\u2801\u2802 ",
        "\u2801\n\u2802",
        "\u2801\r\n\u2802",
        "\u2801\n",
        "\u2801\t\u2802",
    ],
)
def test_describe_rejects_invalid_strings(braille: str) -> None:
    with pytest.raises(ValueError):
        describe_frame(braille)


@pytest.mark.parametrize("value", [None, True, 0x2801, 1.0, b"0"])
def test_describe_rejects_non_strings(value: object) -> None:
    with pytest.raises(TypeError):
        describe_frame(value)


@pytest.mark.parametrize(
    "code_point",
    range(0x2800, 0x2900),
    ids=lambda code_point: f"U+{code_point:04X}",
)
def test_describe_all_unicode_patterns(code_point: int) -> None:
    character = chr(code_point)
    description = describe_frame(character)

    if code_point == 0x2800:
        assert description == "Cell 0: blank"
        return

    unicode_name = name(character)
    dots = unicode_name.rsplit("-", 1)[1]
    label = "dot" if len(dots) == 1 else "dots"
    expected = f"Cell 0: {label} {', '.join(dots)}"

    assert description == expected
