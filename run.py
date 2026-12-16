"""Punto de entrada de desarrollo/produccion para Prisma PME.

Uso:
    .\\.venv\\Scripts\\python.exe run.py            # desarrollo (reload)
    .\\.venv\\Scripts\\python.exe run.py --prod     # produccion (sin reload)
    .\\.venv\\Scripts\\python.exe run.py --seed     # sembrar datos demo
    .\\.venv\\Scripts\\python.exe run.py --port 9000
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
if os.name != "nt":
    VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def _ensure_venv() -> None:
    """Si no se esta usando el venv, re-ejecuta este script con el python del venv."""
    if not VENV_PYTHON.exists():
        print("No se encontro .venv. Creando entorno virtual...")
        subprocess.check_call([sys.executable, "-m", "venv", str(ROOT / ".venv")])
        subprocess.check_call([str(VENV_PYTHON), "-m", "pip", "install", "--upgrade", "pip"])
        subprocess.check_call([str(VENV_PYTHON), "-m", "pip", "install", "-e", "."])
    current = Path(sys.executable).resolve()
    if current != VENV_PYTHON.resolve():
        os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])


def _needs_stamp() -> bool:
    """Detecta una BD con tablas creadas fuera de Alembic (sin version registrada)."""
    from sqlalchemy import inspect, text

    from app.core.database import engine

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    app_tables = tables - {"alembic_version"}
    if not app_tables:
        return False
    if "alembic_version" not in tables:
        return True
    with engine.connect() as conn:
        current = conn.execute(text("SELECT version_num FROM alembic_version")).first()
    return current is None


def _run_migrations() -> None:
    print("Aplicando migraciones...")
    if _needs_stamp():
        print("Base de datos existente sin version de migracion; marcando version actual...")
        subprocess.check_call([sys.executable, "-m", "alembic", "stamp", "head"], cwd=str(ROOT))
    subprocess.check_call([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=str(ROOT))


def _seed() -> None:
    print("Sembrando datos demo...")
    subprocess.check_call([sys.executable, "-m", "app.seeds.seed_demo"], cwd=str(ROOT))


def _is_database_empty() -> bool:
    from app.core.database import SessionLocal
    from app.models.core_auth import Establecimiento, Usuario

    db = SessionLocal()
    try:
        return db.query(Establecimiento).first() is None and db.query(Usuario).first() is None
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Prisma PME runner")
    parser.add_argument("--prod", action="store_true", help="Modo produccion (sin reload)")
    parser.add_argument("--seed", action="store_true", help="Sembrar datos demo antes de arrancar")
    parser.add_argument("--port", type=int, default=8000, help="Puerto (default 8000)")
    parser.add_argument("--host", default="127.0.0.1", help="Host (default 127.0.0.1)")
    args = parser.parse_args()

    _ensure_venv()
    _run_migrations()
    if args.seed or (not args.prod and _is_database_empty()):
        _seed()

    reload_flag = [] if args.prod else ["--reload"]
    cmd = [
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--host", args.host,
        "--port", str(args.port),
        *reload_flag,
    ]
    print(f"Iniciando Prisma PME en http://{args.host}:{args.port}/")
    subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    main()