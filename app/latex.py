"""Turn LaTeX accents such as \\'e or \\c{c} into normal letters."""
import re
import unicodedata

COMBINING = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "=": "\u0304",
             ".": "\u0307", "c": "\u0327", "v": "\u030c", "u": "\u0306", "H": "\u030b", "k": "\u0328", "r": "\u030a"}
LETTERS = {"ss": "ß", "o": "ø", "O": "Ø", "l": "ł", "L": "Ł", "ae": "æ", "AE": "Æ", "aa": "å", "AA": "Å", "i": "ı"}

# \'e  \'{e}  \' e  {\'e}   and, for letter commands, \c{c}  \c c  \v{s}
ACCENT = re.compile(r"""\{?\\(?:(['`^"~=.])\s*|([cvuHkr])(?=[\s{])\s*)(?:\{\\?([A-Za-z])\}|\\?([A-Za-z]))\}?""")
LETTER = re.compile(r"\{?\\(ss|ae|AE|aa|AA|o|O|l|L|i)(?![A-Za-z])(?:\{\})?\s?\}?")


def clean(text: str) -> str:
    """Convert accents outside $...$ and leave the maths alone."""
    if "\\" not in text:
        return text
    parts = text.split("$")
    for i in range(0, len(parts), 2):
        part = ACCENT.sub(lambda m: (m[3] or m[4]) + COMBINING[m[1] or m[2]], parts[i])
        parts[i] = unicodedata.normalize("NFC", LETTER.sub(lambda m: LETTERS[m[1]], part))
    return "$".join(parts)
