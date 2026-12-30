"""Start the app and isolated Python runner together on Windows, macOS or Linux."""

import asyncio
import errno
import os
import socket
from contextlib import ExitStack, nullcontext

import uvicorn

from backend.app import app
from backend.runtime import APP_PORT, HOST, RUNNER_PORT, check_build, runner


class RunnerServer(uvicorn.Server):
    # Only the main server should install process-wide Ctrl+C handlers.
    def capture_signals(self):
        return nullcontext()


def bind(stack: ExitStack, port: int):
    sock = stack.enter_context(socket.socket())
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    else:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((HOST, port))
        sock.listen()
    except OSError as exc:
        advice = {
            errno.EADDRINUSE: "Close any other DSA Coach instance or free this port.",
            errno.EACCES: "Check permission to listen on this local port.",
            errno.EPERM: "Check permission to listen on this local port.",
        }.get(exc.errno, "Check the local network settings.")
        raise SystemExit(f"Cannot open {HOST}:{port}: {exc}. {advice}") from exc
    return sock


async def main(*, ephemeral=False):
    check_build()
    with ExitStack() as stack:
        # Reserve both ports before serving either origin.
        site = bind(stack, 0 if ephemeral else APP_PORT)
        sandbox = bind(stack, 0 if ephemeral else RUNNER_PORT)
        site_port = site.getsockname()[1]
        runner_port = sandbox.getsockname()[1]
        runner.state.app_origin = f"http://{HOST}:{site_port}"
        app.state.runner_origin = f"http://{HOST}:{runner_port}"
        primary = uvicorn.Server(
            uvicorn.Config(app, host=HOST, port=site_port, access_log=False)
        )
        secondary = RunnerServer(
            uvicorn.Config(runner, host=HOST, port=runner_port, access_log=False)
        )
        print(
            f"DSA Coach - open {runner.state.app_origin}/ in your browser. Press Ctrl+C to stop.",
            flush=True,
        )
        async with asyncio.TaskGroup() as group:
            tasks = [
                group.create_task(primary.serve(sockets=[site])),
                group.create_task(secondary.serve(sockets=[sandbox])),
            ]
            while not (
                primary.should_exit
                or secondary.should_exit
                or any(task.done() for task in tasks)
            ):
                await asyncio.sleep(0.2)
            primary.should_exit = secondary.should_exit = True


if __name__ == "__main__":
    try:
        asyncio.run(main(ephemeral=os.getenv("COACH_EPHEMERAL_PORTS") == "1"))
    except KeyboardInterrupt:
        pass
