"""
Small helper for running blocking work (file conversions, downloads) on a
background thread so the CustomTkinter GUI never freezes, then marshalling
the result/exception back onto the Tk main thread safely.
"""
import threading
import traceback


class Worker:
    """
    Runs `target(*args, progress=progress_cb, **kwargs)` on a background
    thread. `progress_cb(message: str, fraction: float | None)` may be
    called from the worker thread; it is safely forwarded to the GUI thread
    via the widget's `.after()`.

    on_done(result, error) is invoked on the Tk main thread when finished.
    error is None on success.
    """

    def __init__(self, widget, target, args=None, kwargs=None,
                 on_progress=None, on_done=None):
        self.widget = widget
        self.target = target
        self.args = args or ()
        self.kwargs = kwargs or {}
        self.on_progress = on_progress
        self.on_done = on_done
        self._thread = None
        self._cancelled = False

    def _progress_cb(self, message, fraction=None):
        if self._cancelled:
            return
        if self.on_progress:
            self.widget.after(0, lambda: self.on_progress(message, fraction))

    def _run(self):
        result, error = None, None
        try:
            result = self.target(*self.args, progress=self._progress_cb, **self.kwargs)
        except Exception as exc:  # noqa - we want to surface any error to the GUI
            error = f"{exc}\n\n{traceback.format_exc()}"
        if not self._cancelled and self.on_done:
            self.widget.after(0, lambda: self.on_done(result, error))

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def cancel(self):
        # Cooperative cancellation only - conversion functions don't check
        # this themselves yet, but downloads can via yt-dlp's stop hooks.
        self._cancelled = True
