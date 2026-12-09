"""Pengawas pembuatan thread untuk tes yang melarang threading.Thread di jalur aplikasi.

Mengganti threading.Thread secara global menghalangi asyncio.to_thread (executor
membuat thread bernama "asyncio_N"), sehingga await menggantung. Pengawas ini
meneruskan semua pembuatan thread ke kelas asli dan hanya mencatat thread
yang bukan milik executor.
"""
import threading
from unittest.mock import patch

_REAL_THREAD = threading.Thread
_EXECUTOR_PREFIXES = ("asyncio_", "ThreadPoolExecutor")


class ThreadSpy:
    def __init__(self):
        self.app_threads = []

    def __call__(self, *args, **kwargs):
        name = str(kwargs.get("name") or "")
        if not name.startswith(_EXECUTOR_PREFIXES):
            self.app_threads.append((args, kwargs))
        return _REAL_THREAD(*args, **kwargs)

    def assert_no_app_threads(self):
        assert not self.app_threads, f"threading.Thread dipanggil aplikasi: {self.app_threads}"


def spy_threads():
    spy = ThreadSpy()
    return patch("threading.Thread", spy), spy
