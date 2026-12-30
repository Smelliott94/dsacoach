"""Static assets served on separate loopback origins."""

import json
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"
HOST = "127.0.0.1"
APP_PORT = 8765
RUNNER_PORT = 8766
APP_ORIGIN = f"http://{HOST}:{APP_PORT}"
RUNNER_ORIGIN = f"http://{HOST}:{RUNNER_PORT}"
LOCAL_HOSTS = [HOST, "localhost", "testserver"]


class Assets(StaticFiles):
    async def get_response(self, path, scope):
        wasm = Path(path).name == "pyodide.asm.wasm"
        compressed = wasm and any(
            token.strip().lower() == "gzip"
            for token in Headers(scope=scope).get("accept-encoding", "").split(",")
        )
        response = await super().get_response(
            path + ".gz" if compressed else path, scope
        )
        if wasm:
            response.headers["Vary"] = "Accept-Encoding"
        if compressed:
            response.headers["Content-Encoding"] = "gzip"
        # Windows registry MIME overrides can prevent modules and WASM from loading.
        types = {
            ".js": "text/javascript",
            ".wasm": "application/wasm",
            ".css": "text/css",
        }
        if content_type := types.get(Path(path).suffix):
            response.headers["Content-Type"] = content_type
        return response


def config_script(**config):
    return Response(
        f"window.runtimeConfig = {json.dumps(config)};",
        media_type="application/javascript",
        headers={"Cache-Control": "no-store"},
    )


def worker_version():
    manifest = DIST / "runtime/version.txt"
    version = manifest.read_text().strip() if manifest.is_file() else ""
    if not re.fullmatch(r"[a-f0-9]{64}", version):
        raise SystemExit("Missing runtime build. Run 'npm run setup' first.")
    return version


def check_build():
    files = [
        "site/index.html",
        "runtime/frame.html",
        "runtime/frame.js",
    ]
    missing = [file for file in files if not (DIST / file).is_file()]
    if missing:
        raise SystemExit(f"Missing build file {missing[0]}. Run 'npm run setup' first.")
    version = worker_version()
    for name in (
        "runner.js",
        "grade.py",
        "pyodide.js",
        "pyodide.asm.js",
        "pyodide.asm.wasm",
        "pyodide.asm.wasm.gz",
        "python_stdlib.zip",
        "pyodide-lock.json",
    ):
        if not (DIST / "runtime" / version / name).is_file():
            raise SystemExit(f"Missing build file {name}. Run 'npm run setup' first.")


runner = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
runner.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
runner.state.app_origin = APP_ORIGIN


@runner.get("/runtime-config.js")
async def runtime_config():
    return config_script(
        appOrigin=runner.state.app_origin, workerURL=f"/{worker_version()}/runner.js"
    )


@runner.middleware("http")
async def restrict(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self' 'unsafe-eval'; connect-src 'self'; "
        f"worker-src 'self'; frame-ancestors {runner.state.app_origin}"
    )
    if response.status_code == 200 and re.fullmatch(
        r"/[a-f0-9]{64}/[\w.-]+", request.url.path
    ):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


runner.mount("/", Assets(directory=DIST / "runtime", check_dir=False))
