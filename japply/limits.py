"""Limit sign-ups, so a bot can't use up the day's emails or flood strangers with them.

Counts are kept in memory. They start again when the app restarts, and need a single worker.
"""

import threading
import time
from collections import deque
from ipaddress import ip_address, ip_network

DAY = 24 * 3600


class DailyLimit:
    """Allow `most` uses per key in any 24 hours."""

    def __init__(self, most):
        self.most = most
        self._used = {}  # key -> times, oldest first
        self._lock = threading.Lock()

    def use(self, key=None):
        """Count one use. Return False, counting nothing, if the limit is reached."""
        with self._lock:
            self._forget_old()
            times = self._used.setdefault(key, deque())
            if len(times) >= self.most:
                return False
            times.append(time.monotonic())
            return True

    def reset(self):
        with self._lock:
            self._used.clear()

    def _forget_old(self):
        oldest = time.monotonic() - DAY
        for key, times in list(self._used.items()):
            while times and times[0] <= oldest:
                times.popleft()
            if not times:
                del self._used[key]


def visitor(host):
    """Who a request counts against. One IPv6 connection owns a whole /64 of addresses."""
    try:
        address = ip_address(host)
    except ValueError:
        return host
    if address.version == 4:
        return host
    if address.ipv4_mapped:
        return str(address.ipv4_mapped)
    return str(ip_network((address, 64), strict=False))
