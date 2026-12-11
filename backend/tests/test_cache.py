import time

import pytest

from app.cache import ttl_cache


class Source:
    """Stands in for Yahoo: counts how many times it is really called."""

    def __init__(self):
        self.calls = 0

    @ttl_cache(60)
    def get(self, key):
        self.calls += 1
        if key == "bad":
            raise ValueError("no data")
        return {"key": key, "items": [1, 2]}

    @ttl_cache(60, skip_empty=True)
    def news(self, key):
        self.calls += 1
        return [] if key == "empty" else [{"title": key}]

    @ttl_cache(1)
    def short(self, key):
        self.calls += 1
        return key


@pytest.fixture(autouse=True)
def fresh_caches():
    """The cache is shared by all Source objects, so empty it for every test."""
    for method in (Source.get, Source.news, Source.short):
        method.cache_clear()
    yield


def test_second_call_uses_the_cache():
    source = Source()
    source.get("AAPL")
    source.get("AAPL")
    assert source.calls == 1


def test_different_arguments_are_cached_separately():
    source = Source()
    source.get("AAPL")
    source.get("MSFT")
    assert source.calls == 2


def test_callers_cannot_change_cached_data():
    source = Source()
    first = source.get("AAPL")
    first["items"].append(99)
    assert source.get("AAPL")["items"] == [1, 2]


def test_errors_are_not_cached():
    source = Source()
    for _ in range(2):
        try:
            source.get("bad")
        except ValueError:
            pass
    assert source.calls == 2


def test_empty_results_are_not_cached_when_skip_empty():
    source = Source()
    source.news("empty")
    source.news("empty")
    assert source.calls == 2


def test_non_empty_results_are_cached_when_skip_empty():
    source = Source()
    source.news("AAPL")
    source.news("AAPL")
    assert source.calls == 1


def test_entries_expire_after_the_ttl():
    source = Source()
    source.short("x")
    time.sleep(1.1)
    source.short("x")
    assert source.calls == 2


def test_cache_clear_forces_a_new_call():
    source = Source()
    source.get("AAPL")
    Source.get.cache_clear()
    source.get("AAPL")
    assert source.calls == 2
