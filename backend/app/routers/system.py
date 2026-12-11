import socket

from fastapi import APIRouter, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import SERVER_IP
from app.db import engine
from app.responses import success_response

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database_ok = True
    except SQLAlchemyError:
        database_ok = False

    return success_response(
        {
            "hostname": socket.gethostname(),
            "ip": SERVER_IP,
            "database": database_ok,
        }
    )


@router.get("/whoami")
def whoami(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    location = "local" if client_ip in ("127.0.0.1", SERVER_IP) else "remote"

    return success_response(
        {
            "client_ip": client_ip,
            "server_ip": SERVER_IP,
            "location": location,
        }
    )