#!/usr/bin/env python3
"""Verifica el espejo bidireccional GitHub <-> GitLab usando gh/glab ya autenticados.

Modos:
    python3 scripts/verificar_mirror.py                 # compara HEAD de main
    python3 scripts/verificar_mirror.py --prueba        # crea un tag en cada lado y comprueba que se replica

Espera a que las CI terminen (por defecto hasta 180 s). No modifica main.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone

GH_REPO = "BENDER35/busq_objetos_7000"
GL_PROYECTO = "BENDER_5000%2Fbusq_objetos_7000"


def ejecutar(comando: list[str]) -> tuple[int, str]:
    resultado = subprocess.run(comando, text=True, capture_output=True, check=False)
    return resultado.returncode, resultado.stdout.strip()


def gh(*argumentos: str) -> tuple[int, str]:
    return ejecutar(["gh", "api", *argumentos])


def gl(*argumentos: str) -> tuple[int, str]:
    return ejecutar(["glab", "api", *argumentos])


def sha_github() -> str:
    codigo, salida = gh(f"repos/{GH_REPO}/commits/main", "--jq", ".sha")
    if codigo != 0:
        raise RuntimeError(f"No se pudo leer main en GitHub: {salida}")
    return salida


def sha_gitlab() -> str:
    codigo, salida = gl(f"projects/{GL_PROYECTO}/repository/branches/main")
    if codigo != 0:
        raise RuntimeError(f"No se pudo leer main en GitLab: {salida}")
    try:
        return json.loads(salida)["commit"]["id"]
    except (KeyError, ValueError) as error:
        raise RuntimeError(f"Respuesta inesperada de GitLab: {salida}") from error


def esperar(condicion, mensaje: str, timeout: int) -> bool:
    fin = time.time() + timeout
    while time.time() < fin:
        if condicion():
            print(f"OK: {mensaje}")
            return True
        time.sleep(5)
    print(f"FALLO: {mensaje} (tiempo agotado)")
    return False


def comparar(timeout: int) -> int:
    print("Esperando a que main coincida en ambas plataformas...")
    objetivo = {"gh": "", "gl": ""}

    def sincronizado() -> bool:
        try:
            objetivo["gh"] = sha_github()
            objetivo["gl"] = sha_gitlab()
        except RuntimeError as error:
            print(f"Aviso: {error}")
            return False
        return objetivo["gh"] == objetivo["gl"]

    if not esperar(sincronizado, "main sincronizado", timeout):
        print(f"GitHub: {objetivo['gh'] or '?'}")
        print(f"GitLab: {objetivo['gl'] or '?'}")
        return 1
    print(f"SHA main: {objetivo['gh']}")
    return 0


def prueba(timeout: int) -> int:
    sello = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    tag_gh = f"mirror-gh-{sello}"
    tag_gl = f"mirror-gl-{sello}"
    commit = sha_github()
    print(f"Tags de prueba: {tag_gh} (GitHub) y {tag_gl} (GitLab), desde {commit[:12]}")

    def en_gitlab(nombre: str) -> bool:
        codigo, salida = gl(f"projects/{GL_PROYECTO}/repository/tags?per_page=100")
        if codigo != 0:
            return False
        try:
            return any(t["name"] == nombre for t in json.loads(salida))
        except (ValueError, KeyError, TypeError):
            return False

    def en_github(nombre: str) -> bool:
        codigo, _ = gh(f"repos/{GH_REPO}/git/ref/tags/{nombre}")
        return codigo == 0

    codigo, salida = gh("-X", "POST", f"repos/{GH_REPO}/git/refs", "-f", f"ref=refs/tags/{tag_gh}", "-f", f"sha={commit}")
    if codigo != 0:
        print(f"FALLO al crear el tag en GitHub: {salida}")
        return 1

    exito = esperar(lambda: en_gitlab(tag_gh), "GitHub -> GitLab (tag replicado)", timeout)

    parametros = urllib.parse.urlencode({"tag_name": tag_gl, "ref": commit})
    codigo, salida = gl("-X", "POST", f"projects/{GL_PROYECTO}/repository/tags?{parametros}")
    if codigo != 0:
        print(f"FALLO al crear el tag en GitLab: {salida}")
        exito = False
    else:
        exito = esperar(lambda: en_github(tag_gl), "GitLab -> GitHub (tag replicado)", timeout) and exito

    for nombre in (tag_gh, tag_gl):
        gh("-X", "DELETE", f"repos/{GH_REPO}/git/refs/tags/{nombre}")
        gl("-X", "DELETE", f"projects/{GL_PROYECTO}/repository/tags/{urllib.parse.quote(nombre)}")

    def borrado() -> bool:
        return not any(en_github(n) or en_gitlab(n) for n in (tag_gh, tag_gl))

    exito = esperar(borrado, "tags de prueba eliminados en ambos lados", timeout) and exito
    print("RESULTADO: espejo bidireccional OK" if exito else "RESULTADO: revisar la configuración del espejo")
    return 0 if exito else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prueba", action="store_true", help="crea y borra un tag en ambos lados")
    parser.add_argument("--timeout", type=int, default=180, help="segundos máximos de espera")
    args = parser.parse_args()
    try:
        return prueba(args.timeout) if args.prueba else comparar(args.timeout)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
