"""Sequence pagination with explicit bounds."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Generic, Sequence, TypeVar


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    items: tuple[T, ...]
    number: int
    size: int
    total_items: int

    @property
    def total_pages(self) -> int:
        return ceil(self.total_items / self.size) if self.total_items else 0

    @property
    def last_page_number(self) -> int:
        """Return the page number used for last-page navigation."""

        if not self.total_items:
            return 0
        return self.total_items // self.size + 1

    @property
    def has_next(self) -> bool:
        return self.number < self.total_pages

    @property
    def has_previous(self) -> bool:
        return self.number > 1 and self.total_pages > 0


def paginate(items: Sequence[T], *, page: int = 1, size: int = 20) -> Page[T]:
    if not isinstance(page, int) or isinstance(page, bool):
        raise TypeError("page must be an integer")
    if not isinstance(size, int) or isinstance(size, bool):
        raise TypeError("size must be an integer")
    if page < 1:
        raise ValueError("page must be at least 1")
    if not 1 <= size <= 100:
        raise ValueError("size must be between 1 and 100")
    start = (page - 1) * size
    return Page(tuple(items[start : start + size]), page, size, len(items))
