"""Decides whether the ESP32 link is up from the age of the last /wheel_states.

Plain Python with no ROS imports, so the logic is tested without a ROS graph.
Times are seconds on one clock (the node's clock, which is sim time in sim).
"""

from dataclasses import dataclass

WAITING = 'waiting'
STALE = 'stale'
RECOVERING = 'recovering'
OK = 'ok'


@dataclass(frozen=True)
class LinkStatus:
    state: str  # WAITING, STALE, RECOVERING or OK
    locked: bool
    age_s: float | None  # age of the last message; None before the first
    reason: str


class LinkWatch:
    """Locks while /wheel_states is stale and for a hold time after it comes back.

    stale_timeout_s: a gap longer than this means the link is down.
    recover_hold_s: once messages come back, stay locked this long, so a link
        that drops and recovers repeatedly does not let commands through in
        between.

    It starts locked: until the first message there is no sign that the ESP32
    is listening.
    """

    def __init__(self, stale_timeout_s: float, recover_hold_s: float):
        if stale_timeout_s <= 0.0:
            raise ValueError(f'stale_timeout_s must be > 0, not {stale_timeout_s}')
        if recover_hold_s < 0.0:
            raise ValueError(f'recover_hold_s must be >= 0, not {recover_hold_s}')
        self.stale_timeout_s = stale_timeout_s
        self.recover_hold_s = recover_hold_s
        self._last_msg_s: float | None = None
        self._fresh_since_s: float | None = None

    def message(self, now_s: float) -> None:
        """Record a /wheel_states message received at now_s."""
        last = self._last_msg_s
        # A gap is caught here too, so a gap shorter than the check period
        # still restarts the hold. A clock that jumps back (sim reset) counts
        # as a gap.
        if last is None or now_s < last or now_s - last > self.stale_timeout_s:
            self._fresh_since_s = now_s
        self._last_msg_s = now_s

    def check(self, now_s: float) -> LinkStatus:
        """Return the link state at now_s."""
        last = self._last_msg_s
        if last is None:
            return LinkStatus(WAITING, True, None, 'no /wheel_states received yet')
        if now_s < last:
            # The clock went back (sim reset): wait for new messages.
            self._last_msg_s = None
            self._fresh_since_s = None
            return LinkStatus(WAITING, True, None, 'clock went back; waiting for /wheel_states')
        age = now_s - last
        if age > self.stale_timeout_s:
            self._fresh_since_s = None
            return LinkStatus(
                STALE,
                True,
                age,
                f'/wheel_states is {age:.2f} s old (limit {self.stale_timeout_s:.2f} s)',
            )
        if self._fresh_since_s is None:
            self._fresh_since_s = last
        held = now_s - self._fresh_since_s
        if held < self.recover_hold_s:
            return LinkStatus(
                RECOVERING,
                True,
                age,
                f'/wheel_states back for {held:.2f} s of {self.recover_hold_s:.2f} s',
            )
        return LinkStatus(OK, False, age, '/wheel_states arriving')
