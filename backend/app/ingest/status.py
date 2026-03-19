from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from threading import Lock


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IngestionStatusStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._status = {
            "running": False,
            "started_at": None,
            "finished_at": None,
            "total_files": 0,
            "processed_files": 0,
            "indexed_files": 0,
            "indexed_chunks": 0,
            "current_file": None,
            "files": [],
            "skipped_files": [],
            "last_error": None,
        }

    def start(self, total_files: int) -> None:
        with self._lock:
            self._status = {
                "running": True,
                "started_at": _utc_now(),
                "finished_at": None,
                "total_files": total_files,
                "processed_files": 0,
                "indexed_files": 0,
                "indexed_chunks": 0,
                "current_file": None,
                "files": [],
                "skipped_files": [],
                "last_error": None,
            }

    def mark_current_file(self, file_path: str) -> None:
        with self._lock:
            self._status["current_file"] = file_path

    def record_indexed(self, file_path: str, chunk_count: int) -> None:
        with self._lock:
            self._status["processed_files"] += 1
            self._status["indexed_files"] += 1
            self._status["indexed_chunks"] += chunk_count
            self._status["files"].append(file_path)
            self._status["current_file"] = None

    def record_skipped(self, file_path: str, reason: str) -> None:
        with self._lock:
            self._status["processed_files"] += 1
            self._status["skipped_files"].append({"file": file_path, "reason": reason})
            self._status["current_file"] = None

    def fail(self, message: str) -> None:
        with self._lock:
            self._status["running"] = False
            self._status["finished_at"] = _utc_now()
            self._status["last_error"] = message
            self._status["current_file"] = None

    def finish(self) -> None:
        with self._lock:
            self._status["running"] = False
            self._status["finished_at"] = _utc_now()
            self._status["current_file"] = None

    def snapshot(self) -> dict:
        with self._lock:
            return deepcopy(self._status)


ingestion_status = IngestionStatusStore()
