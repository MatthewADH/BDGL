"""Convert between tactile pixels and eight-dot Unicode braille patterns.

These functions preserve dot patterns, not the linguistic meaning of text.
Coordinates are measured in pixels from the top left, with x increasing
rightward and y downward. Each cell covers two columns and four rows.

The left column contains dots 1, 2, 3, 7 and the right column contains
dots 4, 5, 6, 8, each listed from top to bottom. Dot n occupies bit n - 1
of the eight-bit mask. Add the mask to U+2800 to get the character.

Use encode_frame() and describe_frame() for a single display row.
Use decode_surface() for a single row or a multiline graphic. None of
these operations require a display, screen reader, or Windows backend.
"""

from .surface import Surface

BRAILLE_START = 0x2800
BRAILLE_END = 0x28FF

CELL_WIDTH = 2
CELL_HEIGHT = 4

# DOT_TO_COORD[n - 1] is the (x, y) pixel offset of braille dot n.
DOT_TO_COORD = (
    (0, 0),  # Dot 1
    (0, 1),  # Dot 2
    (0, 2),  # Dot 3
    (1, 0),  # Dot 4
    (1, 1),  # Dot 5
    (1, 2),  # Dot 6
    (0, 3),  # Dot 7
    (1, 3),  # Dot 8
)


def _validate_coordinate(surface: Surface, x: int, y: int) -> None:
    """Check that a whole cell fits at pixel origin (x, y).

    The origin need not align with a cell boundary. The last valid origin
    is (surface.width - 2, surface.height - 4) if a cell fits at all.

    Raises:
        TypeError: Either offset is not a built-in int, including a bool.
        IndexError: The surface is too small or the region is out of bounds.
    """
    if type(x) != int:
        raise TypeError("x must be an integer")
    if type(y) != int:
        raise TypeError("y must be an integer")
    if surface.width < CELL_WIDTH or surface.height < CELL_HEIGHT:
        raise IndexError(
            f"A {CELL_WIDTH} by {CELL_HEIGHT} cell cannot fit anywhere on a {surface.width} by {surface.height} surface"
        )
    if not 0 <= x <= surface.width - CELL_WIDTH:
        raise IndexError(
            f"x is {x}, but must be within 0 and {surface.width - CELL_WIDTH} inclusive"
        )
    if not 0 <= y <= surface.height - CELL_HEIGHT:
        raise IndexError(
            f"y is {y}, but must be within 0 and {surface.height - CELL_HEIGHT} inclusive"
        )


def encode_cell(surface: Surface, x: int = 0, y: int = 0) -> str:
    """Read a 2-by-4 pixel region and return one Unicode braille character.

    The region may start at any pixel where all eight dots fit. The
    coordinates are pixel offsets, not cell indices. Encoding does not
    move, clip, pad, or modify the source pixels.

    Args:
        surface: The surface to read.
        x: Zero-based pixel column of the region's top-left corner.
        y: Zero-based pixel row of the region's top-left corner.

    Returns:
        One character from U+2800 through U+28FF. A fully lowered region
        produces the braille blank U+2800, not an ordinary space.

    Raises:
        TypeError: Either coordinate is not a built-in int. Booleans
            are invalid.
        IndexError: Any part of the cell falls outside the surface.

    Examples:
        >>> image = Surface(5, 6)
        >>> image[1, 1] = True  # Dot 1 relative to the chosen origin.
        >>> image[2, 4] = True  # Dot 8 of the same cell.
        >>> hex(ord(encode_cell(image, 1, 1)))
        '0x2881'
    """
    _validate_coordinate(surface, x, y)
    cell = 0
    # Read dot 8 first so dot 1 ends up in the least significant bit.
    for coord in reversed(DOT_TO_COORD):
        cell += surface[x + coord[0], y + coord[1]]
        cell <<= 1
    # Undo the extra shift after the final dot.
    cell >>= 1

    return chr(BRAILLE_START + cell)


def encode_frame(surface: Surface) -> str:
    """Encode a four-pixel-high surface as one row of Unicode braille.

    Read pairs of columns from left to right. Preserve all blank cells,
    including leading and trailing blanks. This function does not check
    the width against a particular display.

    Args:
        surface: A surface with an even width and a height of four pixels.

    Returns:
        One braille character per pair of pixel columns, with no line
        ending. The string has exactly surface.width // 2 characters.

    Raises:
        ValueError: The width is odd or the height is not four pixels.

    Examples:
        >>> frame = Surface(36, 4)
        >>> frame[35, 3] = True
        >>> row = encode_frame(frame)
        >>> len(row), hex(ord(row[-1]))
        (18, '0x2880')
    """
    if surface.width % CELL_WIDTH != 0:
        raise ValueError(
            f"surface.width must be a multiple of {CELL_WIDTH}, not {surface.width}"
        )
    if surface.height != CELL_HEIGHT:
        raise ValueError(f"surface.height must be {CELL_HEIGHT}, not {surface.height}")

    encoded_frame = ""
    for x in range(0, surface.width, CELL_WIDTH):
        encoded_frame += encode_cell(surface, x)

    return encoded_frame


def _validate_braille_cell(character: str) -> None:
    """Check the length and Unicode range of a string supplied by the caller.

    Raises:
        ValueError: The string does not contain exactly one character in
            U+2800 through U+28FF. An ordinary space is not a braille blank.
    """
    if len(character) != 1:
        raise ValueError(f"character must be length 1, not {len(character)}")
    if not BRAILLE_START <= ord(character) <= BRAILLE_END:
        message = (
            f"U+{ord(character):04X} is not a valid braille cell. "
            f"Expected a character between U+{BRAILLE_START:04X} "
            f"and U+{BRAILLE_END:04X}."
        )
        if character == " ":
            message += " Use U+2800 for a blank cell."

        raise ValueError(message)


def _decode_cell_into(
    character: str,
    surface: Surface,
    x: int,
    y: int,
) -> None:
    """Overwrite a 2-by-4 region with a previously validated braille cell.

    The caller must validate the character with _validate_braille_cell()
    before calling this helper. This function checks the destination
    bounds before writing. It sets both raised and lowered pixels and
    leaves pixels outside the region unchanged.

    Args:
        character: One validated Unicode braille character.
        surface: Destination surface to update in place.
        x: Zero-based pixel column of the region's top-left corner.
        y: Zero-based pixel row of the region's top-left corner.

    Raises:
        TypeError: Either coordinate is not a built-in int.
        IndexError: The complete cell does not fit at the specified origin.
    """
    _validate_coordinate(surface, x, y)

    cell = ord(character) - BRAILLE_START
    for coord in DOT_TO_COORD:
        surface[x + coord[0], y + coord[1]] = bool(1 & cell)
        cell >>= 1


def decode_cell(character: str) -> Surface:
    r"""Return a new 2-by-4 surface for a single Unicode braille character.

    Args:
        character: One braille pattern from U+2800 through U+28FF.

    Returns:
        An independent surface with dots 1, 2, 3, 7 in the left column
        and dots 4, 5, 6, 8 in the right column, from top to bottom.

    Raises:
        TypeError: The argument is not a built-in str.
        ValueError: The string does not contain exactly one braille pattern.

    Examples:
        >>> cell = decode_cell("\u2840")  # Dot 7
        >>> cell[0, 3], cell[1, 3]
        (True, False)
    """
    if type(character) != str:
        raise TypeError(
            f"Expected character to be an str, got {type(character).__name__} instead"
        )
    _validate_braille_cell(character)

    surface = Surface(CELL_WIDTH, CELL_HEIGHT)
    _decode_cell_into(character, surface, 0, 0)
    return surface


def decode_surface(braille: str, *, pad: bool = False) -> Surface:
    r"""Decode one or more rows of Unicode braille into a new surface.

    Use U+2800 to represent a blank cell. A row of braille blanks is
    valid; an empty row or an ordinary space is not. The decoder checks
    row lengths and characters before allocating the destination surface.

    Args:
        braille: Nonempty rows separated by any line boundary recognized
            by str.splitlines(). Line endings may be mixed. One final
            line ending does not create an additional row.
        pad: If False, require equal row lengths. If True, align each row
            to the left and fill missing cells on the right with lowered
            dots. Empty rows are invalid in both modes.

    Returns:
        A surface two pixels wide per cell in the longest row and four
        pixels high per row. Cell column c in row r starts at pixel
        (2 * c, 4 * r), counting from zero.

    Raises:
        TypeError: The input is not a built-in str.
        ValueError: The input or a row is empty, a row contains a
            non-braille character, or row lengths differ with padding
            disabled. Invalid characters are reported using one-based
            line and column numbers. A column counts cells, not pixels.

    Examples:
        >>> image = decode_surface("\u2801\n\u2800\u2880", pad=True)
        >>> image.width, image.height
        (4, 8)
        >>> image[0, 0], image[3, 7], image[3, 3]
        (True, True, False)
    """
    if type(braille) != str:
        raise TypeError(
            f"Expected braille to be an str, got {type(braille).__name__} instead"
        )

    braille_lines = braille.splitlines()

    height = len(braille_lines)
    if height == 0:
        raise ValueError("Cannot decode an empty string")

    width = len(braille_lines[0])
    if not pad:
        if width == 0:
            raise ValueError("Line 1 is blank")
        for i, line in enumerate(braille_lines):
            if len(line) == 0:
                raise ValueError(f"Line {i + 1} is blank")
            elif len(line) != width:
                raise ValueError(f"Line {i + 1} is a different length than Line 1")
    else:
        for i, line in enumerate(braille_lines):
            if len(line) == 0:
                raise ValueError(f"Line {i + 1} is blank")
            elif len(line) > width:
                width = len(line)

    for i, line in enumerate(braille_lines):
        for j, character in enumerate(line):
            try:
                _validate_braille_cell(character)
            except ValueError as error:
                raise ValueError(f"Line {i + 1}, column {j + 1}: {error}") from error

    # Unwritten cells at the right of shorter rows start lowered.
    surface = Surface(width * CELL_WIDTH, height * CELL_HEIGHT)
    for i, line in enumerate(braille_lines):
        for j, character in enumerate(line):
            _decode_cell_into(character, surface, j * CELL_WIDTH, i * CELL_HEIGHT)

    return surface


def describe_frame(braille: str, *, include_codes: bool = False) -> str:
    r"""Return a text description of each cell in one braille row.

    Cell indices start at zero, matching the frame's cursor routing
    indices. Dot numbers start at one and appear in ascending order.
    An invalid character is reported by its zero-based cell index.

    Args:
        braille: A nonempty row of Unicode braille patterns with no line
            ending. Use U+2800 for a blank cell.
        include_codes: Append the two-digit hexadecimal dot mask and the
            Unicode code point to each cell description.

    Returns:
        One line per cell, including blanks, without a trailing newline.
        Each line identifies the cell as blank or lists its raised dots.
        The function does not print the description.

    Raises:
        TypeError: The input is not a built-in str.
        ValueError: The frame is empty or contains a non-braille character,
            including a line break.

    Examples:
        >>> print(describe_frame("\u2809\u2800\u2880"))
        Cell 0: dots 1, 4
        Cell 1: blank
        Cell 2: dot 8
        >>> describe_frame("\u2809", include_codes=True)
        'Cell 0: dots 1, 4 (0x09, U+2809)'
    """
    if type(braille) != str:
        raise TypeError(
            f"Expected braille to be an str, got {type(braille).__name__} instead"
        )
    if len(braille) == 0:
        raise ValueError("Cannot describe an empty frame")

    description = ""
    for i, cell_str in enumerate(braille):
        try:
            _validate_braille_cell(cell_str)
        except ValueError as error:
            raise ValueError(f"Cell {i}: {error}") from error
        # The low eight bits of a braille code point are its dot mask.
        cell_int = ord(cell_str)
        dots = []
        for j in range(CELL_WIDTH * CELL_HEIGHT):
            if cell_int & 1:
                dots.append(j + 1)
            cell_int >>= 1
        description += f"Cell {i}: "
        if len(dots) == 0:
            description += "blank"
        elif len(dots) == 1:
            description += f"dot {dots[0]}"
        else:
            description += f"dots {dots[0]}"
            for dot in dots[1:]:
                description += f", {dot}"
        if include_codes:
            description += (
                f" (0x{ord(cell_str) - BRAILLE_START:02X}, U+{ord(cell_str):04X})"
            )
        description += "\n"

    return description[:-1]
