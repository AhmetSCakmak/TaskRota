"""AI request limits (NFR-14): per user per minute and per day, and a deployment-wide daily
budget that keeps usage inside the provider's free tier.

Counts are kept in memory, so they reset when the API restarts; with one API process that is
enough for this project. Several processes would need a shared store such as the database.
"""

import threading
import time
from collections import defaultdict, deque

from app.config import get_settings
from app.timeutil import utcnow


class Limiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._minute: dict[int, deque[float]] = defaultdict(deque)
        self._day: dict[int, deque[float]] = defaultdict(deque)
        self._global_day = utcnow().date()
        self._global_count = 0

    def reset(self) -> None:
        self.__init__()

    def user_allowed(self, user_id: int) -> bool:
        """Counts the request if it is allowed."""
        s = get_settings()
        now = time.monotonic()
        with self._lock:
            m, d = self._minute[user_id], self._day[user_id]
            while m and now - m[0] >= 60:
                m.popleft()
            while d and now - d[0] >= 86400:
                d.popleft()
            if len(m) >= s.ai_user_per_minute or len(d) >= s.ai_user_per_day:
                return False
            m.append(now)
            d.append(now)
            return True

    def budget_allowed(self) -> bool:
        """The whole deployment's calls today, counted if allowed."""
        s = get_settings()
        with self._lock:
            today = utcnow().date()
            if today != self._global_day:
                self._global_day, self._global_count = today, 0
            if self._global_count >= s.ai_daily_budget:
                return False
            self._global_count += 1
            return True


limiter = Limiter()
