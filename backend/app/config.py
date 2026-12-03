import os
from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing setting {name}. Check your .env file.")
    return value


def _get_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("true", "1", "yes")


DATABASE_URL = _require("DATABASE_URL")
JWT_SECRET = _require("JWT_SECRET")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "20"))
FERNET_KEY = _require("FERNET_KEY")
COOKIE_SECURE = _get_bool("COOKIE_SECURE", False)
SERVER_IP = os.getenv("SERVER_IP", "127.0.0.1")