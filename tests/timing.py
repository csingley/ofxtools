"""
Check that code takes linear time, without depending on how fast the machine is.
"""

# stdlib imports
import gc
import time
from collections.abc import Callable
from typing import Any


def _fastest(func: Callable[[Any], object], arg: Any, repeat: int) -> float:
    """Seconds that the fastest of repeat calls of func(arg) took"""
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        func(arg)
        times.append(time.perf_counter() - start)
    return min(times)


def assert_linear(
    func: Callable[[Any], object],
    make: Callable[[int], Any],
    n: int,
    *,
    repeat: int = 3,
) -> None:
    """
    Assert that func(make(size)) takes time linear in size.  For input 4 times
    as long, linear time takes about 4 times as long and quadratic time 16; the
    check allows 8, plus a millisecond for timer noise on input that fails
    fast.  Each size is timed at its fastest of repeat calls, without garbage
    collection, so that a pause doesn't count.
    """
    small, large = make(n), make(4 * n)
    enabled = gc.isenabled()
    gc.disable()
    try:
        fast = _fastest(func, small, repeat)
        slow = _fastest(func, large, repeat)
    finally:
        if enabled:
            gc.enable()
    assert slow < 8 * fast + 0.001, (
        f"{slow * 1000:.1f} ms for input of size {4 * n}, against "
        f"{fast * 1000:.1f} ms for size {n}: not linear time"
    )
