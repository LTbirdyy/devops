from prometheus_client import Counter, Gauge, Histogram

from app.config import settings

# Tráfego e taxa de erros: contagem de requisições por método, rota e status HTTP
REQUESTS = Counter(
    "http_requests_total",
    "Total de requisições HTTP",
    ["method", "path", "status"],
)

# Latência: histograma permite calcular p50/p95/p99 no Grafana
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Duração das requisições HTTP em segundos",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Requisições HTTP em andamento",
)

# Métricas de negócio
URLS_SHORTENED = Counter("urls_shortened", "Total de URLs encurtadas")
REDIRECTS = Counter(
    "redirects",
    "Total de redirecionamentos, por origem da resposta (cache ou db)",
    ["source"],
)

# Versão em execução: o dashboard mostra qual deploy está no ar
APP_INFO = Gauge("app_info", "Informações da aplicação", ["version"])
APP_INFO.labels(version=settings.APP_VERSION).set(1)

# Consumo de recursos (CPU, memória) vem das métricas padrão `process_*` do
# prometheus_client, que são expostas automaticamente no /metrics.
