"""
Verifica se a stack de observabilidade está funcionando de ponta a ponta.

  1. Espera a aplicação e o Prometheus ficarem prontos.
  2. Gera tráfego e espera o Prometheus coletar as métricas.
  3. Consulta tráfego, taxa de erros, latência e consumo de memória.
  4. (Opcional) Confere se o Grafana está no ar e com o dashboard carregado.

Sai com código diferente de zero se algo essencial faltar, para o pipeline falhar.
Só usa a biblioteca padrão do Python.

Uso:
    python scripts/observability_check.py \
        --app http://localhost:8000 --prometheus http://localhost:9090 \
        --grafana http://localhost:3000 --summary "$GITHUB_STEP_SUMMARY"

A senha do Grafana vem da variável de ambiente GRAFANA_ADMIN_PASSWORD.
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from generate_traffic import run_traffic

DASHBOARD_TITLE = "Encurtador de URLs - Observabilidade"


def _get_json(url: str, headers: dict | None = None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)


def _wait(description: str, check, timeout: float = 120, interval: float = 3):
    """Repete `check()` até ele retornar algo verdadeiro ou o tempo acabar."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            result = check()
            if result:
                print(f"OK: {description}")
                return result
        except (urllib.error.URLError, OSError, KeyError, ValueError):
            pass
        time.sleep(interval)
    print(f"ERRO: tempo esgotado esperando: {description}")
    sys.exit(1)


def _query(prometheus: str, expr: str):
    url = f"{prometheus}/api/v1/query?" + urllib.parse.urlencode({"query": expr})
    result = _get_json(url)["data"]["result"]
    return result


def _scalar(prometheus: str, expr: str):
    result = _query(prometheus, expr)
    if not result:
        return None
    value = float(result[0]["value"][1])
    return None if value != value else value  # NaN vira None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default="http://localhost:8000")
    parser.add_argument("--prometheus", default="http://localhost:9090")
    parser.add_argument("--grafana", default=None, help="URL do Grafana (opcional)")
    parser.add_argument("--duration", type=float, default=20, help="segundos de tráfego")
    parser.add_argument("--summary", default=None, help="arquivo onde escrever o resumo em Markdown")
    args = parser.parse_args()

    _wait("aplicação respondendo ao /health", lambda: _get_json(f"{args.app}/health")["status"] == "ok")
    _wait(
        "Prometheus coletando a aplicação (up = 1)",
        lambda: (_query(args.prometheus, 'up{job="app"}') or [{"value": [0, "0"]}])[0]["value"][1] == "1",
    )

    print(f"Gerando tráfego por {args.duration:.0f}s...")
    traffic = run_traffic(args.app, args.duration, rps=8)
    time.sleep(12)  # dá tempo de o Prometheus coletar o final do tráfego

    metrics = {
        "version": (_query(args.prometheus, "app_info") or [{"metric": {}}])[0]["metric"].get("version"),
        "requests_total": _scalar(args.prometheus, "sum(http_requests_total)"),
        "rate": _scalar(args.prometheus, "sum(rate(http_requests_total[1m]))"),
        "error_ratio": _scalar(
            args.prometheus,
            'sum(rate(http_requests_total{status=~"[45].."}[1m])) / sum(rate(http_requests_total[1m]))',
        ),
        "p95": _scalar(
            args.prometheus,
            "histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[1m])))",
        ),
        "memory": _scalar(args.prometheus, 'process_resident_memory_bytes{job="app"}'),
        "urls": _scalar(args.prometheus, "sum(urls_shortened_total)"),
    }

    problems = [name for name in ("version", "requests_total", "rate", "p95", "memory") if metrics[name] is None]

    grafana_line = None
    if args.grafana:
        password = os.environ.get("GRAFANA_ADMIN_PASSWORD", "")
        auth = base64.b64encode(f"admin:{password}".encode()).decode()
        headers = {"Authorization": f"Basic {auth}"}
        _wait("Grafana respondendo", lambda: _get_json(f"{args.grafana}/api/health").get("database") == "ok")
        found = _get_json(f"{args.grafana}/api/search?type=dash-db", headers)
        titles = [item["title"] for item in found]
        grafana_line = DASHBOARD_TITLE in titles
        if not grafana_line:
            problems.append("dashboard do Grafana não encontrado")

    def fmt(value, template):
        return "sem dados" if value is None else template.format(value)

    lines = [
        "### Verificação de observabilidade",
        "",
        "| Indicador | Valor |",
        "|---|---|",
        f"| Versão em execução | `{metrics['version']}` |",
        f"| Requisições (total coletado) | {fmt(metrics['requests_total'], '{:.0f}')} |",
        f"| Tráfego | {fmt(metrics['rate'], '{:.2f} req/s')} |",
        f"| Taxa de erros (4xx e 5xx) | {fmt(metrics['error_ratio'], '{:.1%}')} |",
        f"| Latência p95 | {fmt(metrics['p95'], '{:.1f} ms') if metrics['p95'] is None else '{:.1f} ms'.format(metrics['p95'] * 1000)} |",
        f"| Memória da aplicação | {fmt(metrics['memory'], '{:.1f} MB') if metrics['memory'] is None else '{:.1f} MB'.format(metrics['memory'] / 1e6)} |",
        f"| URLs encurtadas | {fmt(metrics['urls'], '{:.0f}')} |",
        f"| Tráfego sintético enviado | {traffic['total']} requisições |",
    ]
    if grafana_line is not None:
        lines.append(f"| Dashboard no Grafana | {'carregado' if grafana_line else 'NÃO encontrado'} |")
    report = "\n".join(lines) + "\n"
    print("\n" + report)

    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write(report)

    if problems:
        print("FALHA: faltaram dados ou componentes:", ", ".join(problems))
        return 1
    print("Observabilidade OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
