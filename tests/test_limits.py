from japply import limits
from japply.limits import DAY, DailyLimit, visitor


def test_limit_is_per_key_and_ends_after_a_day(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(limits.time, "monotonic", lambda: clock[0])
    limit = DailyLimit(1)
    assert limit.use("a") and limit.use("b")
    assert not limit.use("a")
    clock[0] = DAY
    assert limit.use("a")
    assert list(limit._used) == ["a"]


def test_ipv6_addresses_on_one_connection_are_one_visitor():
    assert visitor("2001:db8:1:2::1") == visitor("2001:db8:1:2:ffff::9")
    assert visitor("2001:db8:1:2::1") != visitor("2001:db8:1:3::1")
    assert visitor("::ffff:203.0.113.5") == visitor("203.0.113.5")
    assert visitor("testclient") == "testclient"
