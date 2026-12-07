"""
Gera tráfego sintético para a aplicação, para o dashboard do Grafana ter dados.

Uso:
    python scripts/generate_traffic.py --url http://localhost:8000 --duration 60 --rps 5

Só usa a biblioteca padrão do Python (nenhuma instalação necessária).
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.request


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Não segue redirecionamentos: queremos medir o nosso redirect, não visitar o site de destino."""

    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _request(method: str, url: str, body: dict | None = None) -> int:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with _opener.open(req, timeout=5) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:  # 3xx/4xx/5xx chegam aqui
        return err.code, err.read()


def run_traffic(base_url: str, duration: float, rps: float) -> dict:
    """Envia requisições variadas por `duration` segundos. Retorna um resumo."""
    base_url = base_url.rstrip("/")
    codes: list[str] = []
    counts: dict[int, int] = {}
    deadline = time.time() + duration
    interval = 1.0 / rps if rps > 0 else 0

    while time.time() < deadline:
        roll = random.random()
        if roll < 0.25 or not codes:
            status, body = _request(
                "POST", f"{base_url}/shorten",
                {"url": f"https://www.example.com/pagina/{random.randint(1, 10_000)}"},
            )
            if status == 200:
                codes.append(json.loads(body)["short_code"])
        elif roll < 0.80:
            status, _ = _request("GET", f"{base_url}/{random.choice(codes)}")
        elif roll < 0.92:
            status, _ = _request("GET", f"{base_url}/nao-existe-{random.randint(1, 999)}")
        else:
            status, _ = _request("GET", f"{base_url}/health")
        counts[status] = counts.get(status, 0) + 1
        time.sleep(interval)

    return {"total": sum(counts.values()), "por_status": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--duration", type=float, default=30, help="segundos")
    parser.add_argument("--rps", type=float, default=5, help="requisições por segundo")
    args = parser.parse_args()
    print(f"Gerando tráfego em {args.url} por {args.duration:.0f}s...")
    print(run_traffic(args.url, args.duration, args.rps))
