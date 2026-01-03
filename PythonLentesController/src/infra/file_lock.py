import os
import time


class FileLock:
    """
    Lock simples via arquivo .lock, usando criação exclusiva.
    Ajuda a evitar duas execuções simultâneas gravando no mesmo Excel.
    """
    def __init__(self, lock_path: str, timeout_s: float = 10.0, poll_s: float = 0.1):
        self.lock_path = lock_path
        self.timeout_s = timeout_s
        self.poll_s = poll_s
        self._fd = None

    def __enter__(self):
        start = time.time()
        while True:
            try:
                self._fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
                os.write(self._fd, str(os.getpid()).encode("utf-8"))
                return self
            except FileExistsError:
                if time.time() - start > self.timeout_s:
                    raise TimeoutError("Não foi possível obter lock do arquivo. Outro processo pode estar usando.")
                time.sleep(self.poll_s)

    def __exit__(self, exc_type, exc, tb):
        try:
            if self._fd is not None:
                os.close(self._fd)
            if os.path.exists(self.lock_path):
                os.unlink(self.lock_path)
        except Exception:
            # lock best-effort
            pass
