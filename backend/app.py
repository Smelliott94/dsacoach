import turso_serverless
from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from backend.auth import routes as auth
from backend.learning import routes as learning
from backend.runtime import DIST, LOCAL_HOSTS, RUNNER_ORIGIN, Assets, config_script

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(auth.router)
app.include_router(learning.router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)


@app.exception_handler(turso_serverless.Error)
async def turso_error(request: Request, exc: turso_serverless.Error):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Turso is unavailable. Check your connection and database credentials, then reload."
        },
    )


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method != "GET" and (
        request.headers.get("content-type") != "application/json"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        from fastapi.responses import Response

        return Response(status_code=403)
    response = await call_next(request)
    if request.url.path.startswith(("/auth/", "/api/auth/", "/api/assessment/status")):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


app.state.runner_origin = RUNNER_ORIGIN


@app.get("/runtime-config.js")
async def runtime_config():
    return config_script(runnerOrigin=app.state.runner_origin)


app.mount("/", Assets(directory=DIST / "site", html=True, check_dir=False))
