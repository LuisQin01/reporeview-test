import pytest

from reporeview_test.cache import TenantCache


def test_cache_is_tenant_aware() -> None:
    cache: TenantCache[str] = TenantCache()
    cache.set("tenant-a", "profile", "A")
    cache.set("tenant-b", "profile", "B")

    assert cache.get("tenant-a", "profile") == "A"
    assert cache.get("tenant-b", "profile") == "B"


def test_cache_expires_using_monotonic_clock() -> None:
    now = [10.0]
    cache: TenantCache[str] = TenantCache(clock=lambda: now[0])
    cache.set("tenant-a", "profile", "value", ttl=5)

    now[0] = 14.99
    assert cache.get("tenant-a", "profile") == "value"
    now[0] = 15.0
    assert cache.get("tenant-a", "profile") is None


def test_cache_delete_reports_presence() -> None:
    cache: TenantCache[str] = TenantCache()
    cache.set("tenant-a", "key", "value")

    assert cache.delete("tenant-a", "key")
    assert not cache.delete("tenant-a", "key")


def test_cache_rejects_non_positive_ttl() -> None:
    cache: TenantCache[str] = TenantCache()

    with pytest.raises(ValueError):
        cache.set("tenant-a", "key", "value", ttl=0)


def test_resource_cache_helpers_round_trip_value() -> None:
    cache: TenantCache[str] = TenantCache()

    cache.set_resource(" Tenant-A ", " Profile-1 ", "value")

    assert cache.get_resource("tenant-a", "profile-1") == "value"
    assert cache.get_resource("tenant-a", "missing") is None
