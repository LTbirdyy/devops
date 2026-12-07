import json
import logging
import sys
from datetime import datetime, timezone

# Campos extras que o middleware anexa a cada log de requisição
EXTRA_FIELDS = ("method", "path", "status", "duration_ms", "client")


class JsonFormatter(logging.Formatter):
    """Formata cada log como uma linha JSON (fácil de coletar e consultar no Loki)."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in EXTRA_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    """Configura o logger da aplicação para escrever JSON na saída padrão."""
    logger = logging.getLogger("app")
    if not logger.handlers:  # evita handlers duplicados com --reload
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    # O log de acesso do uvicorn é texto puro; o nosso middleware já registra em JSON
    logging.getLogger("uvicorn.access").disabled = True
    return logger
