import pytest

from app.utils.base62 import decode_base62, encode_base62


@pytest.mark.parametrize(
    "value",
    [0, 1, 61, 62, 63, 62**6 - 1, 62**6, 62**8 + 12345],
)
def test_base62_round_trip(value: int) -> None:
    assert decode_base62(encode_base62(value)) == value


def test_encoding_uses_the_expected_character_order() -> None:
    assert encode_base62(61) == "00000z"
    assert encode_base62(62) == "000010"


def test_encoding_expands_after_six_character_capacity() -> None:
    code = encode_base62(62**6)

    assert code == "1000000"
    assert len(code) == 7
    assert decode_base62(code) == 62**6


@pytest.mark.parametrize("value", [-1, -62**6])
def test_encoding_rejects_negative_values(value: int) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        encode_base62(value)


@pytest.mark.parametrize("code", ["", "abc!"])
def test_decoding_rejects_empty_or_invalid_codes(code: str) -> None:
    with pytest.raises(ValueError):
        decode_base62(code)


def test_encoding_rejects_invalid_minimum_length() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        encode_base62(1, min_length=0)
