import pytest

from reporeview_test.validation import normalize_identifier, require_text


def test_require_text_trims_without_changing_case() -> None:
    assert require_text("  Display Name  ", field_name="name") == "Display Name"


def test_identifier_is_trimmed_and_casefolded() -> None:
    assert normalize_identifier("  STRASSE  ", field_name="key") == "strasse"


@pytest.mark.parametrize("value", [None, 10, True])
def test_text_helpers_reject_non_strings(value: object) -> None:
    with pytest.raises(TypeError, match="field must be a string"):
        require_text(value, field_name="field")  # type: ignore[arg-type]


@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_text_helpers_reject_empty_values(value: str) -> None:
    with pytest.raises(ValueError, match="field must not be empty"):
        normalize_identifier(value, field_name="field")
