import json
import logging

from prometheus_client import REGISTRY

from app.logging_config import JsonFormatter


def test_metrics_endpoint_exposes_prometheus_format(client):
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    body = response.text
    assert "http_requests_total" in body
    assert "http_request_duration_seconds_bucket" in body
    assert "app_info" in body
    assert "process_resident_memory_bytes" in body  # consumo de recursos


def test_requests_are_counted_by_route_and_status(client):
    labels = {"method": "GET", "path": "/{short_code}", "status": "404"}
    before = REGISTRY.get_sample_value("http_requests_total", labels) or 0
    client.get("/codigo-inexistente")
    after = REGISTRY.get_sample_value("http_requests_total", labels)
    assert after == before + 1


def test_shorten_increments_business_counter(client):
    before = REGISTRY.get_sample_value("urls_shortened_total") or 0
    client.post("/shorten", json={"url": "https://www.example.com/metricas"})
    assert REGISTRY.get_sample_value("urls_shortened_total") == before + 1


def test_redirect_counts_source(client):
    code = client.post("/shorten", json={"url": "https://www.example.com/origem"}).json()["short_code"]
    labels = {"source": "cache"}
    before = REGISTRY.get_sample_value("redirects_total", labels) or 0
    client.get(f"/{code}", follow_redirects=False)  # acabou de ser criada, está no cache
    assert REGISTRY.get_sample_value("redirects_total", labels) == before + 1


def test_json_formatter_outputs_valid_json():
    record = logging.LogRecord("app", logging.INFO, __file__, 1, "request", None, None)
    record.method = "GET"
    record.status = 200
    data = json.loads(JsonFormatter().format(record))
    assert data["message"] == "request"
    assert data["method"] == "GET"
    assert data["status"] == 200
    assert "timestamp" in data
