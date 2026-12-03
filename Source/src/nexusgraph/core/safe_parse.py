"""Process-isolated parsing with timeouts.

Document parsers run inside a long-lived helper process. If a file makes a parser hang,
exhaust memory or crash, the helper is terminated and restarted, the file is marked as
"timed out"/"could not be read", and the app keeps running normally.
"""
from __future__ import annotations

import logging
import multiprocessing as mp
import threading
from typing import Optional

from .models import STATUS_ERROR, STATUS_TIMEOUT, ParseResult
from .parser import DEFAULT_MAX_BYTES, parse_file

logger = logging.getLogger(__name__)

RECYCLE_AFTER = 400  # restart the helper periodically to release memory


def _worker_main(conn) -> None:  # pragma: no cover - runs in the child process
    import logging as _logging

    _logging.basicConfig(level=_logging.WARNING)
    while True:
        try:
            msg = conn.recv()
        except (EOFError, OSError, KeyboardInterrupt):
            break
        if not msg or msg[0] == "stop":
            break
        if msg[0] == "parse":
            _cmd, path, max_bytes = msg
            try:
                result = parse_file(path, max_bytes)
            except BaseException as exc:  # never let the helper die silently
                result = ParseResult(STATUS_ERROR, message=f"{type(exc).__name__}: {str(exc)[:160]}")
            try:
                conn.send(result)
            except Exception as exc:
                try:
                    conn.send(ParseResult(STATUS_ERROR, message=f"result_too_large: {type(exc).__name__}"))
                except Exception:
                    break
        elif msg[0] == "ping":
            conn.send("pong")


class ParserProcess:
    """Thread-safe front end for the helper process."""

    def __init__(self, base_timeout: float = 60.0, seconds_per_mb: float = 3.0, in_process: bool = False):
        self.base_timeout = base_timeout
        self.seconds_per_mb = seconds_per_mb
        self.in_process = in_process
        self._ctx = mp.get_context("spawn")
        self._proc = None
        self._conn = None
        self._lock = threading.Lock()
        self._count = 0
        self._aborted = False

    # ------------------------------------------------------------------ lifecycle
    def _start(self) -> None:
        parent, child = self._ctx.Pipe(duplex=True)
        proc = self._ctx.Process(target=_worker_main, args=(child,), daemon=True, name="NexusGraphParser")
        proc.start()
        child.close()
        self._proc, self._conn = proc, parent
        self._count = 0
        logger.info("Parser helper started (pid %s)", proc.pid)

    def _kill(self) -> None:
        proc, conn = self._proc, self._conn
        self._proc, self._conn = None, None
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        if proc is not None:
            try:
                if proc.is_alive():
                    proc.terminate()
                proc.join(timeout=3)
                if proc.is_alive():
                    proc.kill()
                    proc.join(timeout=2)
            except Exception:
                logger.debug("Parser helper cleanup failed", exc_info=True)

    def abort(self) -> None:
        """Cancel a parse that is in progress (called from another thread)."""
        self._aborted = True
        proc = self._proc
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.send(("stop",))
                except Exception:
                    pass
            if self._proc is not None:
                self._proc.join(timeout=1.5)
            self._kill()

    # ------------------------------------------------------------------ parsing
    def timeout_for(self, size_bytes: int) -> float:
        return self.base_timeout + self.seconds_per_mb * (size_bytes / (1024 * 1024))

    def parse(self, path: str, max_bytes: int = DEFAULT_MAX_BYTES, size_bytes: int = 0) -> ParseResult:
        if self.in_process:
            return parse_file(path, max_bytes)
        with self._lock:
            self._aborted = False
            for _attempt in range(2):
                if self._proc is None or not self._proc.is_alive() or self._count >= RECYCLE_AFTER:
                    self._kill()
                    try:
                        self._start()
                    except Exception:
                        logger.exception("Cannot start parser helper; parsing in-process")
                        return parse_file(path, max_bytes)
                assert self._conn is not None
                try:
                    self._conn.send(("parse", path, max_bytes))
                except (BrokenPipeError, EOFError, OSError):
                    self._kill()
                    continue
                self._count += 1
                timeout = self.timeout_for(size_bytes)
                try:
                    ready = self._conn.poll(timeout)
                except (EOFError, OSError):
                    ready = True
                if not ready:
                    logger.warning("Parsing timed out after %.0fs: %s", timeout, path)
                    self._kill()
                    return ParseResult(STATUS_TIMEOUT, message="timeout")
                try:
                    result = self._conn.recv()
                except (EOFError, OSError):
                    self._kill()
                    if self._aborted:
                        return ParseResult(STATUS_ERROR, message="cancelled")
                    logger.warning("Parser helper crashed while reading %s", path)
                    return ParseResult(STATUS_ERROR, message="parser_crashed")
                if isinstance(result, ParseResult):
                    return result
                return ParseResult(STATUS_ERROR, message="bad_parser_reply")
            return ParseResult(STATUS_ERROR, message="parser_unavailable")

    def ping(self, timeout: float = 20.0) -> bool:
        """Used by tests and diagnostics: True when the helper answers."""
        with self._lock:
            if self._proc is None or not self._proc.is_alive():
                self._start()
            assert self._conn is not None
            self._conn.send(("ping",))
            return bool(self._conn.poll(timeout)) and self._conn.recv() == "pong"


_shared: Optional[ParserProcess] = None


def shared_parser() -> ParserProcess:
    global _shared
    if _shared is None:
        _shared = ParserProcess()
    return _shared
