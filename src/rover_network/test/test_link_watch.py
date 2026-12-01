"""LinkWatch decides the link lock from message times alone."""

import pytest
from rover_network.link_watch import OK, RECOVERING, STALE, WAITING, LinkWatch

STALE_S = 0.5
HOLD_S = 1.0


def feed(watch, start_s, end_s, rate_hz=50.0):
    """Send messages at rate_hz from start_s up to (not including) end_s."""
    n = round((end_s - start_s) * rate_hz)
    for i in range(n):
        watch.message(start_s + i / rate_hz)


def test_starts_locked_and_waiting():
    status = LinkWatch(STALE_S, HOLD_S).check(0.0)
    assert status.locked
    assert status.state == WAITING
    assert status.age_s is None


def test_unlocks_only_after_the_hold():
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 10.0, 10.9)
    assert watch.check(10.9).state == RECOVERING
    feed(watch, 10.9, 11.1)
    status = watch.check(11.1)
    assert status.state == OK
    assert not status.locked


def test_locks_when_messages_stop():
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 0.0, 2.0)
    assert not watch.check(2.0).locked
    # Last message at 1.98 s; still fresh at 2.48 s, stale just after.
    assert not watch.check(2.47).locked
    status = watch.check(2.49)
    assert status.locked
    assert status.state == STALE
    assert status.age_s == pytest.approx(0.51)


def test_gap_restarts_the_hold():
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 0.0, 2.0)
    assert watch.check(3.0).state == STALE
    feed(watch, 3.0, 3.5)
    assert watch.check(3.5).state == RECOVERING
    feed(watch, 3.5, 4.0)
    assert watch.check(4.0).state == OK


def test_gap_between_checks_is_still_caught():
    # Messages stop for 0.6 s, but no check falls inside the gap.
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 0.0, 2.0)
    assert watch.check(2.0).state == OK
    feed(watch, 2.6, 2.7)
    assert watch.check(2.7).state == RECOVERING


def test_short_gap_does_not_lock():
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 0.0, 2.0)
    feed(watch, 2.4, 2.5)  # 0.42 s without a message, under the timeout
    assert watch.check(2.5).state == OK


def test_clock_going_back_locks_and_restarts_the_hold():
    watch = LinkWatch(STALE_S, HOLD_S)
    feed(watch, 100.0, 102.0)
    assert watch.check(102.0).state == OK
    status = watch.check(1.0)  # sim reset
    assert status.locked
    assert status.state == WAITING
    feed(watch, 1.0, 1.5)
    assert watch.check(1.5).state == RECOVERING
    feed(watch, 1.5, 2.0)
    assert watch.check(2.0).state == OK


def test_zero_hold_unlocks_on_the_first_message():
    watch = LinkWatch(STALE_S, 0.0)
    watch.message(5.0)
    assert watch.check(5.0).state == OK


@pytest.mark.parametrize(('stale', 'hold'), [(0.0, 1.0), (-1.0, 1.0), (0.5, -0.1)])
def test_rejects_bad_settings(stale, hold):
    with pytest.raises(ValueError):
        LinkWatch(stale, hold)
