from pathlib import Path

patterns = [
    0,    # Blank
    1,    # Dot 1
    2,    # Dot 2
    4,    # Dot 3
    8,    # Dot 4
    16,   # Dot 5
    32,   # Dot 6
    64,   # Dot 7
    128,  # Dot 8
    255,  # All dots
    71,   # Left column
    184,  # Right column
]

text = "".join(chr(0x2800 + pattern) for pattern in patterns)

Path("patterns.txt").write_text(text, encoding="utf-8")