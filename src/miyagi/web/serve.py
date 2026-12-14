"""`miyagi serve`: the web UI on 127.0.0.1, never on another interface."""

import socket

import uvicorn

from miyagi import MiyagiError
from miyagi.instance import Instance
from miyagi.web import create_app

HOST = "127.0.0.1"
DEFAULT_PORT = 8765


def serve(instance: Instance, *, port: int = DEFAULT_PORT) -> None:
    """Serve until interrupted; refuse a port in use."""
    with socket.socket() as probe:
        try:
            probe.bind((HOST, port))
        except OSError:
            raise MiyagiError(f"port {port} is in use; pick another with --port") from None
    print(f"miyagi on http://{HOST}:{port}/ (Ctrl-C stops it)")
    uvicorn.run(create_app(instance), host=HOST, port=port, log_level="warning")
