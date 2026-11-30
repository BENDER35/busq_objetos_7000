#!/usr/bin/env python3
"""Crea el ZIP de release con el código fuente y la documentación.

    python3 scripts/empaquetar.py --version 1.0.0
"""

from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
INCLUIDOS = [
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    ".gitignore",
    ".gitlab-ci.yml",
    "docs",
    "python",
    "dotnet",
    "scripts/empaquetar.py",
    "scripts/verificar_mirror.py",
    ".github/workflows",
]
EXCLUIDOS = {"__pycache__", "bin", "obj", ".venv", "release", ".git"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--salida", default="", help="ruta del ZIP")
    args = parser.parse_args()

    destino = Path(args.salida) if args.salida else RAIZ / "release" / f"busq_objetos_7000_v{args.version}.zip"
    destino.parent.mkdir(parents=True, exist_ok=True)
    prefijo = f"busq_objetos_7000_v{args.version}"

    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archivo:
        for relativo in INCLUIDOS:
            origen = RAIZ / relativo
            if not origen.exists():
                continue
            if origen.is_file():
                archivo.write(origen, f"{prefijo}/{relativo}")
                continue
            for ruta in sorted(origen.rglob("*")):
                if not ruta.is_file() or any(parte in EXCLUIDOS for parte in ruta.parts):
                    continue
                archivo.write(ruta, f"{prefijo}/{ruta.relative_to(RAIZ).as_posix()}")

    sha = hashlib.sha256(destino.read_bytes()).hexdigest()
    print(f"ZIP: {destino}")
    print(f"Tamaño: {destino.stat().st_size} bytes")
    print(f"SHA256: {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
