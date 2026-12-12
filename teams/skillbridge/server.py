"""SkillBridge HTTP server & REST API (zero external dependencies)."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from data.store import SkillBridgeStore, _resolve_sample_file
from engine.evaluator import run_benchmarks
from engine.extractor import extract_skills_from_cv_text, parse_project_description
from engine.matcher import compute_org_skill_gaps, match_project

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
BENCHMARK_PATH = BASE_DIR / "data" / "benchmark.json"

STORE = SkillBridgeStore()


class SkillBridgeHandler(BaseHTTPRequestHandler):
    """Handles static frontend assets and REST API requests."""

    def log_message(self, format: str, *args: Any) -> None:
        # Clean concise request log
        print(f"[SkillBridge] {self.address_string()} - {format % args}")

    def _send_json(self, data: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def _serve_static(self, rel_path: str) -> None:
        if rel_path in ("", "/"):
            rel_path = "index.html"
        safe_path = (STATIC_DIR / rel_path.lstrip("/")).resolve()
        if not str(safe_path).startswith(str(STATIC_DIR.resolve())) or not safe_path.is_file():
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        mime, _ = mimetypes.guess_type(str(safe_path))
        content = safe_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(
                {
                    "status": "ok",
                    "dataset_mode": STORE.dataset_mode,
                    "employees": len(STORE.raw_employees),
                    "projects": len(STORE.projects),
                }
            )
            return

        if path == "/api/employees":
            profiles = STORE.get_profiles()
            self._send_json(
                {
                    "dataset_mode": STORE.dataset_mode,
                    "count": len(profiles),
                    "employees": profiles,
                    "approved_assignments": STORE.approved_assignments,
                }
            )
            return

        if path == "/api/projects":
            self._send_json({"projects": STORE.projects})
            return

        if path == "/api/gaps":
            profiles = STORE.get_profiles()
            self._send_json(compute_org_skill_gaps(profiles, STORE.projects))
            return

        if path == "/api/metrics":
            sample_emp = _resolve_sample_file("employees.json")
            self._send_json(run_benchmarks(BENCHMARK_PATH, sample_emp))
            return

        self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except ValueError:
            self._send_json({"error": "Invalid JSON payload"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/dataset/mode":
            mode = body.get("mode", "official_8")
            if mode not in ("official_8", "nimbus_60"):
                self._send_json({"error": "Invalid mode"}, HTTPStatus.BAD_REQUEST)
                return
            STORE.reset(mode=mode)
            self._send_json(
                {
                    "dataset_mode": STORE.dataset_mode,
                    "count": len(STORE.raw_employees),
                }
            )
            return

        if path == "/api/projects/analyze":
            project_id = body.get("project_id")
            if project_id:
                project = next((p for p in STORE.projects if p["id"] == project_id), None)
                if not project:
                    self._send_json({"error": "Project not found"}, HTTPStatus.NOT_FOUND)
                    return
                extracted_project = dict(project)
                extracted_project["extraction_mode"] = "structured_preset"
            else:
                description = body.get("description", "").strip()
                if not description:
                    self._send_json(
                        {"error": "Provide project_id or description"}, HTTPStatus.BAD_REQUEST
                    )
                    return
                extracted_project = parse_project_description(
                    description=description,
                    name=body.get("name", "Custom Project") or "Custom Project",
                    duration_weeks=int(body.get("duration_weeks", 12)),
                )
            profiles = STORE.get_profiles()
            result = match_project(extracted_project, profiles)
            result["project"]["extraction_mode"] = extracted_project.get(
                "extraction_mode", "deterministic_nlp"
            )
            self._send_json(result)
            return

        if path == "/api/cv/extract":
            text = body.get("text", "").strip()
            if not text:
                self._send_json({"error": "CV text is required"}, HTTPStatus.BAD_REQUEST)
                return
            self._send_json(extract_skills_from_cv_text(text))
            return

        if path == "/api/employees":
            profile = STORE.add_employee(body)
            self._send_json({"employee": profile}, HTTPStatus.CREATED)
            return

        if path.startswith("/api/employees/") and path.endswith("/correct"):
            emp_id = path.split("/")[3]
            action = body.get("action", "add")
            skill = body.get("skill", "").strip()
            note = body.get("note", "").strip()
            if action not in ("add", "remove") or not skill:
                self._send_json(
                    {"error": "Valid action (add/remove) and skill required"},
                    HTTPStatus.BAD_REQUEST,
                )
                return
            updated = STORE.apply_employee_correction(emp_id, action, skill, note)
            if not updated:
                self._send_json({"error": "Employee not found"}, HTTPStatus.NOT_FOUND)
                return
            self._send_json({"employee": updated})
            return

        if path == "/api/assignments/decide":
            try:
                res = STORE.decide_assignment(
                    project_id=body["project_id"],
                    project_name=body.get("project_name", "Project"),
                    role=body["role"],
                    employee_id=body["employee_id"],
                    allocation_percent=int(body.get("allocation_percent", 0)),
                    decision=body.get("decision", "approved"),
                )
            except (KeyError, ValueError) as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            self._send_json(res)
            return

        self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), SkillBridgeHandler)
    print(f"SkillBridge running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run SkillBridge server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)
