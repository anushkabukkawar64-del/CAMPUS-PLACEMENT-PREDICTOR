"""HTTP server serving the Campus Placement Predictor API and static frontend."""

from __future__ import annotations

import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import DATASET_PATH, EDA_PLOT_CATALOG, EDA_PLOTS_DIR, EVALUATION_RESULTS_PATH, FRONTEND_DIR  # noqa: E402
from backend.model_service import ModelNotLoadedError, PlacementModelService, ValidationError, load_evaluation_results  # noqa: E402

MODEL_SERVICE = PlacementModelService()


def scan_eda_plots() -> list[dict[str, Any]]:
    """Inspect eda_plots/ for actual EDA image files without fabricating charts."""
    results: list[dict[str, Any]] = []
    for item in EDA_PLOT_CATALOG:
        matched_file: Path | None = None
        if EDA_PLOTS_DIR.exists():
            for candidate in item["candidates"]:
                candidate_path = EDA_PLOTS_DIR / candidate
                if candidate_path.is_file():
                    matched_file = candidate_path
                    break

        results.append(
            {
                "key": item["key"],
                "title": item["title"],
                "description": item["description"],
                "available": matched_file is not None,
                "image_url": f"/eda_plots/{matched_file.name}" if matched_file else None,
                "expected_filename": item["candidates"][0],
            }
        )
    return results


class PlacementRequestHandler(BaseHTTPRequestHandler):
    """Handles REST API endpoints and serves static frontend and EDA assets."""

    server_version = "CampusPlacementPredictor/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Keep server stdout clean and structured."""
        sys.stdout.write(f"[HTTP] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()

    def _send_json(self, status_code: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, file_path: Path) -> None:
        if not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        content_type, _ = mimetypes.guess_type(str(file_path))
        if not content_type:
            content_type = "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            content_type = f"{content_type}; charset=utf-8"

        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        req_path = unquote(parsed.path)

        if req_path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "backend": "python-http-sklearn",
                    "dataset_present": DATASET_PATH.is_file(),
                    **MODEL_SERVICE.status(),
                },
            )
            return

        if req_path == "/api/analytics":
            self._send_json(
                HTTPStatus.OK,
                {
                    "dataset_present": DATASET_PATH.is_file(),
                    "plots": scan_eda_plots(),
                },
            )
            return

        if req_path == "/api/results":
            results = MODEL_SERVICE.evaluation_results or load_evaluation_results()
            if results is None:
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {
                        "results_available": False,
                        "message": "Evaluation results not generated yet. Run python3 backend/train_model.py.",
                    },
                )
                return
            self._send_json(HTTPStatus.OK, {"results_available": True, **results})
            return

        if req_path.startswith("/eda_plots/"):
            rel_name = req_path.removeprefix("/eda_plots/")
            safe_target = (EDA_PLOTS_DIR / rel_name).resolve()
            if not str(safe_target).startswith(str(EDA_PLOTS_DIR.resolve())):
                self.send_error(HTTPStatus.FORBIDDEN, "Access denied")
                return
            self._serve_file(safe_target)
            return

        # Serve static frontend assets and SPA fallback
        if req_path == "/" or req_path == "":
            self._serve_file(FRONTEND_DIR / "index.html")
            return

        rel_frontend = req_path.lstrip("/")
        target = (FRONTEND_DIR / rel_frontend).resolve()
        if str(target).startswith(str(FRONTEND_DIR.resolve())) and target.is_file():
            self._serve_file(target)
            return

        # Fallback to index.html for client-side routes
        if "." not in Path(rel_frontend).name:
            self._serve_file(FRONTEND_DIR / "index.html")
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        req_path = unquote(parsed.path)

        if req_path == "/api/reload-model":
            loaded = MODEL_SERVICE.reload()
            self._send_json(
                HTTPStatus.OK if loaded else HTTPStatus.SERVICE_UNAVAILABLE,
                MODEL_SERVICE.status(),
            )
            return

        if req_path != "/api/predict":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint."})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0 or content_length > 65536:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid or empty request payload."})
            return

        try:
            raw_body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(raw_body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON payload."})
            return

        try:
            result = MODEL_SERVICE.predict(payload)
            self._send_json(HTTPStatus.OK, result)
        except ValidationError as exc:
            self._send_json(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                {
                    "prediction_available": False,
                    "error_type": "validation_error",
                    "message": str(exc),
                    "field_errors": exc.field_errors,
                },
            )
        except ModelNotLoadedError as exc:
            from backend.model_service import validate_prediction_payload

            validated = validate_prediction_payload(payload)
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {
                    "prediction_available": False,
                    "error_type": "model_not_loaded",
                    "message": str(exc),
                    "validated_input": validated,
                },
            )


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the multi-threaded HTTP server."""
    server = ThreadingHTTPServer((host, port), PlacementRequestHandler)
    print(f"Campus Placement Predictor running at http://{host}:{port}")
    print(f"Model status: {MODEL_SERVICE.status()}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run Campus Placement Predictor server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)
