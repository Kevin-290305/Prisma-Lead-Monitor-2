import json
import logging
from datetime import datetime, timezone

_logger = logging.getLogger("leadmonitor")


def log(nivel: str, evento: str, **campos) -> None:
    registro = {"ts": datetime.now(timezone.utc).isoformat(), "nivel": nivel, "evento": evento, **campos}
    getattr(_logger, nivel if nivel in ("info", "warning", "error") else "info")(
        json.dumps(registro, ensure_ascii=False, default=str)
    )


class SemQueryStringFilter(logging.Filter):
    """Remove a query string dos logs de acesso (pode conter ?secret=)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple) and len(record.args) >= 3 and isinstance(record.args[2], str):
            args = list(record.args)
            args[2] = args[2].split("?", 1)[0]
            record.args = tuple(args)
        return True
