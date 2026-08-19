import pytest

from reporeview_test.pagination import paginate


def test_pagination_returns_metadata_and_slice() -> None:
    page = paginate(list(range(12)), page=2, size=5)

    assert page.items == (5, 6, 7, 8, 9)
    assert page.total_items == 12
    assert page.total_pages == 3
    assert page.has_previous
    assert page.has_next


def test_empty_page_has_zero_total_pages() -> None:
    page = paginate([], page=1, size=10)

    assert page.total_pages == 0
    assert not page.has_next
    assert not page.has_previous


def test_last_page_number_tracks_a_partial_final_page() -> None:
    page = paginate(list(range(7)), page=1, size=3)

    assert page.last_page_number == 3
    assert page.last_page_number == page.total_pages


@pytest.mark.parametrize("page,size", [(0, 10), (1, 0), (1, 101)])
def test_pagination_rejects_invalid_bounds(page: int, size: int) -> None:
    with pytest.raises(ValueError):
        paginate([], page=page, size=size)
