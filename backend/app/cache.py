import copy
import functools
import threading
import time

_MAX_ENTRIES = 500


def ttl_cache(seconds: int, skip_empty: bool = False):
    """Cache a method's result for `seconds`, keyed by its arguments.

    - Exceptions are never cached, so a bad ticker is re-checked next time.
    - skip_empty=True also skips empty results ([] or None), so a temporary
      Yahoo failure that returns an empty list isn't remembered.
    - Results are deep-copied on the way out, so callers can modify what they
      get (for example, adding a sentiment label) without changing the cache.
    """

    def decorator(func):
        store = {}  # key -> (expires_at, value)
        lock = threading.Lock()

        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            now = time.monotonic()

            with lock:
                hit = store.get(key)
                if hit and hit[0] > now:
                    return copy.deepcopy(hit[1])

            value = func(self, *args, **kwargs)

            if skip_empty and not value:
                return value

            with lock:
                if len(store) >= _MAX_ENTRIES:
                    # Drop expired entries, then the oldest if still full
                    for k in [k for k, (exp, _) in store.items() if exp <= now]:
                        del store[k]
                    if len(store) >= _MAX_ENTRIES:
                        oldest = min(store, key=lambda k: store[k][0])
                        del store[oldest]
                store[key] = (now + seconds, copy.deepcopy(value))

            return value

        wrapper.cache_clear = lambda: store.clear()
        return wrapper

    return decorator
