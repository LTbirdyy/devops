import time
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse, FileResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import URL
from app.schemas import URLCreateRequest, URLResponse
from app.shortener import create_unique_short_code
from app.cache import get_cached_url, set_cached_url
from app.config import settings
from app.logging_config import setup_logging
from app.metrics import IN_PROGRESS, LATENCY, REDIRECTS, REQUESTS, URLS_SHORTENED

# Cria as tabelas no banco caso ainda não existam.
# Em um cenário mais avançado isso seria feito via migrations (ex: Alembic).
Base.metadata.create_all(bind=engine)

logger = setup_logging()

app = FastAPI(title="Encurtador de URLs", version=settings.APP_VERSION)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Mede latência, conta requisições por status e registra um log JSON de cada uma."""
    if request.url.path == "/metrics":
        return await call_next(request)

    start = time.perf_counter()
    IN_PROGRESS.inc()
    status = 500  # se a requisição lançar exceção não tratada, conta como erro 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        duration = time.perf_counter() - start
        IN_PROGRESS.dec()
        # Usa o padrão da rota (ex: /{short_code}) e não o caminho real, para
        # não criar uma série de métricas nova para cada link encurtado.
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        REQUESTS.labels(request.method, path, str(status)).inc()
        LATENCY.labels(request.method, path).observe(duration)
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": status,
                "duration_ms": round(duration * 1000, 2),
                "client": request.client.host if request.client else None,
            },
        )

STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/")
def serve_frontend():
    """Serve a página HTML simples do encurtador."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/metrics", include_in_schema=False)
def metrics():
    """Expõe as métricas no formato que o Prometheus sabe coletar."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health_check():
    """Endpoint simples para checar se a aplicação está de pé (usado pelo CI/monitoramento)."""
    return {"status": "ok"}


@app.post("/shorten", response_model=URLResponse)
def shorten_url(payload: URLCreateRequest, request: Request, db: Session = Depends(get_db)):
    """Recebe uma URL longa e retorna um código curto para acessá-la."""
    short_code = create_unique_short_code(db)

    url_entry = URL(short_code=short_code, original_url=str(payload.url))
    db.add(url_entry)
    db.commit()
    db.refresh(url_entry)

    # Já deixa no cache, já que acabou de ser criada (provável acesso em breve)
    set_cached_url(short_code, url_entry.original_url)
    URLS_SHORTENED.inc()

    base_url = str(request.base_url).rstrip("/")
    return URLResponse(
        short_code=url_entry.short_code,
        original_url=url_entry.original_url,
        short_url=f"{base_url}/{url_entry.short_code}",
    )


@app.get("/{short_code}")
def redirect_to_original(short_code: str, db: Session = Depends(get_db)):
    """Redireciona do código curto para a URL original, usando cache antes do banco."""
    cached_url = get_cached_url(short_code)
    if cached_url:
        REDIRECTS.labels(source="cache").inc()
        return RedirectResponse(url=cached_url)

    url_entry = db.query(URL).filter(URL.short_code == short_code).first()
    if not url_entry:
        raise HTTPException(status_code=404, detail="Código não encontrado")

    url_entry.access_count += 1
    db.commit()

    set_cached_url(short_code, url_entry.original_url)
    REDIRECTS.labels(source="db").inc()
    return RedirectResponse(url=url_entry.original_url)
