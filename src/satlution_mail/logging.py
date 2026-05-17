from __future__ import annotations

import json
import logging
import logging.handlers
import queue
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from satlution_mail.models import RuntimeConfig
from satlution_mail.serialization import to_jsonable


class RuntimeLogger:
    def __init__(self, config: RuntimeConfig, cycle_id: int | None = None) -> None:
        self.config = config
        self.cycle_id = cycle_id
        self._queue: queue.Queue[logging.LogRecord] = queue.Queue()
        self._listener: logging.handlers.QueueListener | None = None
        self.logger = logging.getLogger(f"satlution_mail.{cycle_id or 'runtime'}")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()
        self.logger.propagate = False

    def start(self) -> None:
        log_dir = _log_dir(self.config, self.cycle_id)
        log_dir.mkdir(parents=True, exist_ok=True)
        queue_handler = logging.handlers.QueueHandler(self._queue)
        self.logger.addHandler(queue_handler)

        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        file_handler = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)

        self._listener = logging.handlers.QueueListener(
            self._queue,
            file_handler,
            stream_handler,
            respect_handler_level=True,
        )
        self._listener.start()

    def stop(self) -> None:
        if self._listener is None:
            raise RuntimeError("RuntimeLogger.stop() called before start()")
        self._listener.stop()

    def event(self, step: str, event: str, message: str, **extra: Any) -> None:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cycle_id": self.cycle_id,
            "step": step,
            "event": event,
            "message": message,
            "extra": to_jsonable(extra),
        }
        event_path = _log_dir(self.config, self.cycle_id) / "events.jsonl"
        event_path.parent.mkdir(parents=True, exist_ok=True)
        with event_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")
        self.logger.info("%s %s %s", step, event, message)


@contextmanager
def runtime_logger(config: RuntimeConfig, cycle_id: int | None = None) -> Iterator[RuntimeLogger]:
    logger = RuntimeLogger(config, cycle_id)
    logger.start()
    try:
        yield logger
    finally:
        logger.stop()


def _log_dir(config: RuntimeConfig, cycle_id: int | None) -> Path:
    if cycle_id is None:
        return config.paths.log_root / "runtime"
    return config.paths.log_root / "cycles" / f"cycle_{cycle_id:04d}"

