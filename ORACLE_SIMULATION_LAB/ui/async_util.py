"""Thread helpers: do slow work off the GUI thread and deliver results through the Tk event loop."""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from typing import Any, Callable

_queue: "queue.Queue[tuple[Callable, tuple]]" = queue.Queue()


def post(fn: Callable, *args: Any) -> None:
    """Thread-safe: schedule fn(*args) on the GUI thread."""
    _queue.put((fn, args))


def run_async(work: Callable[[], Any], done: Callable[[Any], None] | None = None,
              error: Callable[[Exception], None] | None = None) -> None:
    def runner():
        try:
            result = work()
        except Exception as exc:  # noqa: BLE001
            if error:
                post(error, exc)
            return
        if done:
            post(done, result)
    threading.Thread(target=runner, daemon=True).start()


def pump(root, interval_ms: int = 40) -> None:
    """Drain queued callbacks on the GUI thread. Call once after creating the root window."""
    try:
        for _ in range(100):
            fn, args = _queue.get_nowait()
            try:
                fn(*args)
            except tk.TclError:
                pass  # widget destroyed meanwhile
            except Exception:  # noqa: BLE001
                import logging
                logging.getLogger("oracle").exception("UI callback failed")
    except queue.Empty:
        pass
    try:
        root.after(interval_ms, pump, root, interval_ms)
    except tk.TclError:
        pass
