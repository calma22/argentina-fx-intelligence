"""Manage embedded PostgreSQL (Windows portable) or system PostgreSQL (Linux)."""

import os
import platform
import subprocess
import time
from pathlib import Path


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _windows_pg_bin() -> Path | None:
    pg = get_project_root() / ".tools" / "postgres" / "pgsql" / "bin"
    return pg if (pg / "pg_ctl.exe").exists() else None


def is_postgres_ready(host: str = "localhost", port: int = 5432) -> bool:
    if platform.system() == "Windows":
        pg_bin = _windows_pg_bin()
        if pg_bin:
            result = subprocess.run(
                [str(pg_bin / "pg_isready.exe"), "-h", host, "-p", str(port)],
                capture_output=True,
            )
            return result.returncode == 0
    result = subprocess.run(
        ["pg_isready", "-h", host, "-p", str(port)],
        capture_output=True,
    )
    return result.returncode == 0


def ensure_database_exists() -> None:
    db_url = os.environ.get(
        "DATABASE_URL", "postgresql://argfx@localhost:5432/argentina_fx"
    )
    if platform.system() == "Windows":
        pg_bin = _windows_pg_bin()
        if not pg_bin:
            return
        check = subprocess.run(
            [
                str(pg_bin / "psql.exe"), "-h", "localhost", "-U", "argfx",
                "-d", "postgres", "-tAc",
                "SELECT 1 FROM pg_database WHERE datname='argentina_fx'",
            ],
            capture_output=True,
            text=True,
        )
        if check.stdout.strip() != "1":
            subprocess.run(
                [str(pg_bin / "createdb.exe"), "-h", "localhost", "-U", "argfx", "argentina_fx"],
                check=False,
            )
    else:
        check = subprocess.run(
            ["sudo", "-u", "postgres", "psql", "-tAc",
             "SELECT 1 FROM pg_database WHERE datname='argentina_fx'"],
            capture_output=True,
            text=True,
        )
        if check.stdout.strip() != "1":
            subprocess.run(
                ["sudo", "-u", "postgres", "createdb", "argentina_fx"],
                check=False,
            )


def start_postgres() -> None:
    if is_postgres_ready():
        ensure_database_exists()
        return

    root = get_project_root()

    if platform.system() == "Windows":
        pg_bin = _windows_pg_bin()
        if not pg_bin:
            raise RuntimeError(
                "PostgreSQL not found. Run install-agent.ps1 first."
            )
        pg_data = root / ".tools" / "pgdata"
        if not pg_data.exists():
            subprocess.run(
                [
                    str(pg_bin / "initdb.exe"), "-D", str(pg_data),
                    "-U", "argfx", "--auth-local=trust", "--auth-host=trust",
                ],
                check=True,
            )
        log_file = root / ".tools" / "pg.log"
        subprocess.run(
            [str(pg_bin / "pg_ctl.exe"), "-D", str(pg_data), "-l", str(log_file), "start"],
            check=True,
        )
        for _ in range(30):
            if is_postgres_ready():
                ensure_database_exists()
                return
            time.sleep(1)
        raise RuntimeError("PostgreSQL failed to start")
    else:
        subprocess.run(["sudo", "systemctl", "start", "postgresql"], check=False)
        for _ in range(30):
            if is_postgres_ready():
                ensure_database_exists()
                return
            time.sleep(1)
        raise RuntimeError("PostgreSQL failed to start. Run: sudo systemctl start postgresql")
