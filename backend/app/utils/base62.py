BASE62_CHARACTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
BASE62_BASE = len(BASE62_CHARACTERS)
DEFAULT_CODE_LENGTH = 6

_CHARACTER_VALUES = {
    character: value for value, character in enumerate(BASE62_CHARACTERS)
}


def encode_base62(value: int, min_length: int = DEFAULT_CODE_LENGTH) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("value must be an integer")
    if value < 0:
        raise ValueError("value must be non-negative")
    if isinstance(min_length, bool) or not isinstance(min_length, int):
        raise TypeError("min_length must be an integer")
    if min_length < 1:
        raise ValueError("min_length must be at least 1")

    digits: list[str] = []
    while value:
        value, remainder = divmod(value, BASE62_BASE)
        digits.append(BASE62_CHARACTERS[remainder])

    if not digits:
        digits.append(BASE62_CHARACTERS[0])

    return "".join(reversed(digits)).rjust(min_length, BASE62_CHARACTERS[0])


def decode_base62(code: str) -> int:
    if not isinstance(code, str):
        raise TypeError("code must be a string")
    if not code:
        raise ValueError("code must not be empty")

    value = 0
    for character in code:
        try:
            digit = _CHARACTER_VALUES[character]
        except KeyError as error:
            raise ValueError(f"invalid Base62 character: {character!r}") from error
        value = value * BASE62_BASE + digit

    return value
