"""Tests for single-line frame encoding and multiline surface decoding."""

import pytest

from bdgl.graphics import Surface, decode_surface, encode_frame


def test_encode_frame_preserves_blank_cells_and_cell_order() -> None:
    surface = Surface(10, 4)
    surface[2, 0] = True  # Second cell, dot 1
    surface[7, 3] = True  # Fourth cell, dot 8

    assert encode_frame(surface) == "\u2800\u2801\u2800\u2880\u2800"


@pytest.mark.parametrize("width", [2, 36, 40, 80])
def test_encode_frame_returns_one_character_per_cell(width: int) -> None:
    surface = Surface(width, 4, fill=True)

    assert encode_frame(surface) == "\u28ff" * (width // 2)


@pytest.mark.parametrize(("width", "height"), [(1, 4), (5, 4), (4, 3), (4, 8)])
def test_encode_frame_rejects_invalid_dimensions(width: int, height: int) -> None:
    with pytest.raises(ValueError):
        encode_frame(Surface(width, height))


def test_single_row_round_trips_all_patterns() -> None:
    braille = "".join(chr(code) for code in range(0x2800, 0x2900))

    surface = decode_surface(braille)

    assert (surface.width, surface.height) == (512, 4)
    assert encode_frame(surface) == braille


@pytest.mark.parametrize(
    "ending",
    [
        pytest.param("\n", id="line-feed"),
        pytest.param("\r", id="carriage-return"),
        pytest.param("\r\n", id="crlf"),
        pytest.param("\v", id="vertical-tab"),
        pytest.param("\f", id="form-feed"),
        pytest.param("\x1c", id="file-separator"),
        pytest.param("\x1d", id="group-separator"),
        pytest.param("\x1e", id="record-separator"),
        pytest.param("\x85", id="next-line"),
        pytest.param("\u2028", id="line-separator"),
        pytest.param("\u2029", id="paragraph-separator"),
    ],
)
@pytest.mark.parametrize("final_ending", [False, True])
def test_multiline_coordinates_and_line_endings(
    ending: str,
    final_ending: bool,
) -> None:
    braille = "\u2801\u2800" + ending + "\u2800\u2880"
    if final_ending:
        braille += ending

    surface = decode_surface(braille)

    assert (surface.width, surface.height) == (4, 8)
    for y in range(8):
        for x in range(4):
            expected = (x, y) in ((0, 0), (3, 7))
            assert surface[x, y] is expected, f"Unexpected pixel at ({x}, {y})"


def test_decode_preserves_a_row_of_braille_blanks() -> None:
    surface = decode_surface("\u28ff\n\u2800\n\u28ff")

    assert (surface.width, surface.height) == (2, 12)
    for y in range(12):
        for x in range(2):
            assert surface[x, y] is (not 4 <= y < 8)


@pytest.mark.parametrize(
    "braille",
    [
        "\u2801\u2802\n\u2803",
        "\u2801\n\u2802\u2803",
    ],
    ids=["shorter-second-row", "longer-second-row"],
)
def test_unequal_rows_rejected_by_default(braille: str) -> None:
    with pytest.raises(ValueError, match=r"(?i)line 2\b"):
        decode_surface(braille)


def test_padding_uses_longest_row_and_preserves_left_alignment() -> None:
    braille = "\u2801\n\u2880\u2808\n\u2840"

    surface = decode_surface(braille, pad=True)

    assert (surface.width, surface.height) == (4, 12)
    raised = {(0, 0), (1, 7), (3, 4), (0, 11)}

    for y in range(12):
        for x in range(4):
            expected = (x, y) in raised
            assert surface[x, y] is expected, f"Unexpected pixel at ({x}, {y})"


@pytest.mark.parametrize("pad", [False, True])
@pytest.mark.parametrize(
    "braille",
    [
        "",
        "\n",
        "\n\u2801",
        "\u2801\n\n\u2802",
        "\u2801\n\n",
        "\u2801 \u2802",
        "\u2801\nA",
        "\u2801\t\u2802",
    ],
)
def test_invalid_text_rejected_in_both_modes(braille: str, pad: bool) -> None:
    with pytest.raises(ValueError):
        decode_surface(braille, pad=pad)


@pytest.mark.parametrize("value", [None, 42, b"braille"])
def test_decode_surface_rejects_non_strings(value: object) -> None:
    with pytest.raises(TypeError):
        decode_surface(value)


def test_decode_surface_accepts_mixed_line_endings() -> None:
    surface = decode_surface("\u2801\r\u2802\r\n\u2804\n")

    assert (surface.width, surface.height) == (2, 12)
    assert surface[0, 0] is True  # First row, dot 1
    assert surface[0, 5] is True  # Second row, dot 2
    assert surface[0, 10] is True  # Third row, dot 3
