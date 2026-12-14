import re

_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
_NIE_PREFIX = {"X": "0", "Y": "1", "Z": "2"}
_SHAPE = re.compile(r"^([XYZ]\d{7}|\d{8})([A-Z])$")


def normalize_dni(value: str) -> str:
    """Return the DNI/NIE upper-cased and without spaces or hyphens, or raise ValueError.

    Checks the shape and the control letter, so a typo is caught on entry.
    """
    cleaned = re.sub(r"[\s-]", "", value).upper()
    match = _SHAPE.match(cleaned)
    if not match:
        raise ValueError("Invalid DNI/NIE")
    number, letter = match.groups()
    digits = _NIE_PREFIX.get(number[0], number[0]) + number[1:]
    if _LETTERS[int(digits) % 23] != letter:
        raise ValueError("Invalid DNI/NIE")
    return cleaned
