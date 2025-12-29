from flask import Blueprint
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

metrics_bp = Blueprint('metrics', __name__)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request latency",
    ["endpoint"]
)

@metrics_bp.route("/metrics")
def get_metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}