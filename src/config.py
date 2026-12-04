import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def database_url() -> str:
    """URL de SQLAlchemy. La contraseña va codificada por si tiene caracteres raros."""
    missing = [name for name in ("MYSQL_USER", "MYSQL_PASSWORD") if not os.getenv(name)]
    if missing:
        raise SystemExit(
            "Faltan variables en .env: "
            + ", ".join(missing)
            + ". Copia .env.example a .env y rellénalo."
        )
    user = quote_plus(os.environ["MYSQL_USER"])
    password = quote_plus(os.environ["MYSQL_PASSWORD"])
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    database = os.getenv("MYSQL_DATABASE", "olist")
    return f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{database}"


def server_url() -> str:
    """Misma conexión, sin base de datos, para poder crearla."""
    user = quote_plus(os.environ["MYSQL_USER"])
    password = quote_plus(os.environ["MYSQL_PASSWORD"])
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    return f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/"
