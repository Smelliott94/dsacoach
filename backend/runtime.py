"""Static assets served on separate loopback origins."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"
HOST = "127.0.0.1"
APP_PORT = 8765
RUNNER_PORT = 8766
APP_ORIGIN = f"http://{HOST}:{APP_PORT}"
LOCAL_HOSTS = [HOST, "localhost", "testserver"]


class Assets(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        # Windows registry MIME overrides can prevent modules and WASM from loading.
        types = {
            ".js": "text/javascript",
            ".wasm": "application/wasm",
            ".css": "text/css",
        }
        if content_type := types.get(Path(path).suffix):
            response.headers["Content-Type"] = content_type
        return response


def check_build():
    files = [
        "site/index.html",
        "runtime/frame.html",
        "runtime/frame.js",
        "runtime/runner.js",
        "runtime/grade.py",
        "runtime/pyodide.js",
        "runtime/pyodide.asm.js",
        "runtime/pyodide.asm.wasm",
        "runtime/python_stdlib.zip",
        "runtime/pyodide-lock.json",
    ]
    missing = [file for file in files if not (DIST / file).is_file()]
    if missing:
        raise SystemExit(f"Missing build file {missing[0]}. Run 'npm run setup' first.")


runner = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
runner.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)


@runner.middleware("http")
async def restrict(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self' 'unsafe-eval'; connect-src 'self'; "
        f"worker-src 'self'; frame-ancestors {APP_ORIGIN}"
    )
    return response


runner.mount("/", Assets(directory=DIST / "runtime", check_dir=False))
