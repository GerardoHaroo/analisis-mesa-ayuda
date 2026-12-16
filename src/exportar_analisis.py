"""Crea las vistas del esquema analisis y exporta cada una a resultados/<vista>.csv.

Uso (desde la raíz del repo, con el contenedor arriba y el esquema dw construido):
    python -I src/exportar_analisis.py
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql" / "analisis"
OUT_DIR = ROOT / "resultados"


def env_value(name, default):
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip()
    return default


def psql(*args, stdin=None):
    cmd = ["docker", "compose", "exec", "-T", "db", "psql",
           "-U", env_value("POSTGRES_USER", "mesa"),
           "-d", env_value("POSTGRES_DB", "mesa_ayuda"),
           "-X", "-q", "-v", "ON_ERROR_STOP=1", *args]
    result = subprocess.run(cmd, cwd=ROOT, input=stdin, capture_output=True)
    if result.returncode != 0:
        sys.exit(result.stderr.decode("utf-8", "replace"))
    return result.stdout


def main():
    files = sorted(SQL_DIR.glob("*.sql"))
    for f in files:
        psql("-f", "-", stdin=f.read_bytes())

    OUT_DIR.mkdir(exist_ok=True)
    for f in files:
        view = re.sub(r"^\d+_", "", f.stem)
        if not view.startswith("p"):
            continue
        data = psql("--csv", "-c", f"SELECT * FROM analisis.{view}")
        (OUT_DIR / f"{view}.csv").write_bytes(data.replace(b"\r\n", b"\n"))
        rows = data.count(b"\n") - 1
        print(f"{view}.csv: {rows} filas")


if __name__ == "__main__":
    main()
