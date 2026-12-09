#!/usr/bin/env python
"""Crea una entrada de bitacora para registrar un avance.

Uso:
    python scripts/nuevo_avance.py --fase 0 --slice F0.2 --tipo feature \
        --resumen "Esqueleto FastAPI con health y version"

El archivo se crea en docs/estado/bitacora/ con el bloque de metadatos que
lee scripts/verificar_proyecto.py. Despues de generarlo, completa el cuerpo.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BITACORA = RAIZ / "docs" / "estado" / "bitacora"

TIPOS = (
    "planificacion",
    "documentacion",
    "feature",
    "fix",
    "refactor",
    "prueba",
    "infraestructura",
)


def _git(argumentos: list[str]) -> str | None:
    try:
        salida = subprocess.run(
            ["git", *argumentos],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return None
    valor = salida.stdout.strip()
    if salida.returncode != 0 or not valor:
        return None
    return valor


def autor_por_defecto() -> str:
    return _git(["config", "user.name"]) or os.environ.get("USERNAME") or "desconocido"


def agente_por_defecto() -> str:
    for variable in ("AGENTE", "OPENCODE_MODEL", "OPENCODE_AGENT"):
        valor = os.environ.get(variable, "").strip()
        if valor:
            return valor
    return "desconocido"


def a_slug(texto: str, largo: int = 60) -> str:
    normalizado = unicodedata.normalize("NFKD", texto)
    sin_tildes = "".join(c for c in normalizado if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")
    return (slug[:largo].rstrip("-")) or "avance"


def construir_entrada(
    autor: str, agente: str, fase: int, slice_: str, tipo: str, resumen: str
) -> str:
    momento = datetime.now()
    fecha = momento.strftime("%Y-%m-%d %H:%M")
    return f"""---
fecha: {fecha}
autor: {autor}
agente: {agente}
fase: {fase}
slice: {slice_}
tipo: {tipo}
resumen: {resumen}
---

# {resumen}

## Objetivo

Que se buscaba lograr y por que ahora.

## Que se hizo

- Cambio concreto 1.

## Archivos

- `ruta/archivo` - que cambio.

## Decisiones

Ninguna.

## Pendientes

- Pendiente 1.

## Verificacion

```powershell
python scripts/verificar_proyecto.py
```

## Siguiente paso

Slice o tarea concreta que debe tomar el proximo participante.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea una entrada de bitacora.")
    parser.add_argument("--fase", type=int, required=True, help="Numero de fase (0-6).")
    parser.add_argument(
        "--slice",
        dest="slice_",
        required=True,
        help="ID del plan (F0.1, T2.3...), planificacion o transversal.",
    )
    parser.add_argument("--tipo", required=True, choices=TIPOS)
    parser.add_argument("--resumen", required=True, help="Menos de 120 caracteres.")
    parser.add_argument("--autor", default=autor_por_defecto())
    parser.add_argument("--agente", default=agente_por_defecto())
    argumentos = parser.parse_args()

    if not 0 <= argumentos.fase <= 6:
        parser.error("--fase debe estar entre 0 y 6")

    patron_slice = r"(?:[FT]\d\.\d(?:\.\d)?[abc]?|planificacion|transversal)"
    if not re.fullmatch(patron_slice, argumentos.slice_):
        parser.error("--slice debe ser un ID del plan, planificacion o transversal")

    resumen = " ".join(argumentos.resumen.split())
    if not resumen:
        parser.error("--resumen no puede estar vacio")
    if len(resumen) > 119:
        parser.error("--resumen debe tener menos de 120 caracteres")

    BITACORA.mkdir(parents=True, exist_ok=True)
    momento = datetime.now()
    base = f"{momento:%Y-%m-%d-%H%M}-{a_slug(resumen)}"
    destino = BITACORA / f"{base}.md"
    contador = 2
    while destino.exists():
        destino = BITACORA / f"{base}-{contador}.md"
        contador += 1

    destino.write_text(
        construir_entrada(
            argumentos.autor,
            argumentos.agente,
            argumentos.fase,
            argumentos.slice_,
            argumentos.tipo,
            resumen,
        ),
        encoding="utf-8",
    )

    fecha = momento.strftime("%Y-%m-%d %H:%M")
    print(f"Creado: {destino.relative_to(RAIZ)}")
    print()
    print("Ahora completa el cuerpo (Objetivo, Que se hizo, Archivos, Decisiones, Pendientes).")
    print("Luego actualiza docs/estado/ESTADO_ACTUAL.md y deja esta linea:")
    print(f"  `{fecha}` - {argumentos.autor} (agente: {argumentos.agente})")
    print("Y verifica antes de commitear:")
    print("  python scripts/verificar_proyecto.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
