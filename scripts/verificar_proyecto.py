#!/usr/bin/env python
"""Verifica que la documentacion del proyecto sea consistente y este al dia.

Comprueba:
  1. Archivos obligatorios.
  2. Secciones requeridas en docs/estado/ESTADO_ACTUAL.md.
  3. Formato y validez de cada entrada de bitacora.
  4. Que ESTADO_ACTUAL.md no este desactualizado respecto a la bitacora.
  5. Que los IDs del plan existan en el backlog.
  6. Que los ADR referenciados existan y esten completos.
  7. Que los ADR en estado Propuesta esten listados como pendientes.
  8. Tabla de control de avance bien formada.
  9. Enlaces markdown relativos que apunten a archivos existentes.

Uso:
    python scripts/verificar_proyecto.py

Sale con codigo 1 si hay errores.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLAN = RAIZ / "docs" / "plan desarrollo" / "plan_de_ejecucion_y_hitos.md"
BACKLOG = RAIZ / "docs" / "plan desarrollo" / "backlog_y_lista_de_tareas_de_desarrollo_erp_pme.md"
ARQUITECTURA = RAIZ / "docs" / "plan desarrollo" / "arquitectura_y_flujos_del_erp_escolar_pme.md"
ESTADO = RAIZ / "docs" / "estado" / "ESTADO_ACTUAL.md"
BITACORA = RAIZ / "docs" / "estado" / "bitacora"
ADR_DIR = RAIZ / "docs" / "adr"

OBLIGATORIOS = [
    RAIZ / "AGENTS.md",
    RAIZ / "README.md",
    PLAN,
    BACKLOG,
    ARQUITECTURA,
    ESTADO,
    RAIZ / "docs" / "estado" / "PLANTILLA_AVANCE.md",
    RAIZ / "docs" / "adr" / "README.md",
    RAIZ / "scripts" / "nuevo_avance.py",
    RAIZ / "scripts" / "verificar_proyecto.py",
    RAIZ / "scripts" / "respaldar.py",
    RAIZ / "scripts" / "restaurar.py",
    RAIZ / "docs" / "operacion" / "respaldos.md",
]

SECCIONES_ESTADO = [
    "## En una línea",
    "## Fase actual",
    "## Últimos avances",
    "## Avance por fase",
    "## Qué sigue",
    "## Decisiones pendientes",
    "## Bloqueos",
    "## Verificación",
    "## Última actualización",
]

ESTADOS_ADR = {"Propuesta", "Aceptada", "Rechazada", "Sustituida"}
SECCIONES_ADR = [
    "## Contexto",
    "## Decisión",
    "## Alternativas consideradas",
    "## Consecuencias",
    "## Criterios de aceptación",
]
TIPOS_BITACORA = {
    "planificacion",
    "documentacion",
    "feature",
    "fix",
    "refactor",
    "prueba",
    "infraestructura",
}
CAMPOS_BITACORA = ["fecha", "autor", "agente", "fase", "slice", "tipo", "resumen"]
RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
RE_NOMBRE_BITACORA = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
RE_ID = re.compile(r"\b(?:F|T)\d\.\d(?:\.\d)?[abc]?\b")
RE_ADR = re.compile(r"ADR-(\d{3})")
RE_ADR_ARCHIVO = re.compile(r"^ADR-(\d{3})-[a-z0-9-]+\.md$")
RE_ENLACE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
RE_ESCALA = re.compile(r"^\s*\|\s*(\d)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", re.MULTILINE)

errores: list[str] = []
advertencias: list[str] = []


def titulo(texto: str) -> None:
    print()
    print(texto)


def ok(mensaje: str) -> None:
    print(f"  [ok]   {mensaje}")


def fallo(mensaje: str) -> None:
    errores.append(mensaje)
    print(f"  [FALLA] {mensaje}")


def aviso(mensaje: str) -> None:
    advertencias.append(mensaje)
    print(f"  [aviso] {mensaje}")


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")


def frontmatter(texto: str) -> dict[str, str] | None:
    if not texto.startswith("---"):
        return None
    lineas = texto.splitlines()
    try:
        cierre = next(i for i in range(1, len(lineas)) if lineas[i].strip() == "---")
    except StopIteration:
        return None
    datos: dict[str, str] = {}
    for linea in lineas[1:cierre]:
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            datos[clave.strip()] = valor.strip()
    return datos


def verificar_archivos() -> None:
    titulo("1. Archivos obligatorios")
    for ruta in OBLIGATORIOS:
        if ruta.exists():
            ok(f"existe {ruta.relative_to(RAIZ)}")
        else:
            fallo(f"falta {ruta.relative_to(RAIZ)}")
    if not BITACORA.is_dir():
        fallo("falta el directorio docs/estado/bitacora")


def verificar_estado(estado: str) -> str:
    titulo("2. Documento de estado")
    for seccion in SECCIONES_ESTADO:
        if seccion in estado:
            ok(f"seccion `{seccion}`")
        else:
            fallo(f"falta la seccion `{seccion}` en ESTADO_ACTUAL.md")

    partes = estado.split("## Última actualización", 1)
    fecha = ""
    if len(partes) == 2:
        coincidencia = re.search(r"`(\d{4}-\d{2}-\d{2} \d{2}:\d{2})`", partes[1])
        if coincidencia:
            fecha = coincidencia.group(1)
            ok(f"ultima actualizacion declarada: {fecha}")
        else:
            fallo(
                "no se encontro una fecha con formato `AAAA-MM-DD HH:MM` "
                "bajo 'Ultima actualizacion'"
            )
    return fecha


def verificar_bitacora() -> tuple[list[dict[str, str]], str]:
    titulo("3. Entradas de bitacora")
    if not BITACORA.is_dir():
        return [], ""
    archivos = sorted(p for p in BITACORA.glob("*.md"))
    if not archivos:
        fallo("no hay entradas de bitacora")
        return [], ""

    entradas: list[dict[str, str]] = []
    for archivo in archivos:
        nombre = archivo.name
        coincidencia = RE_NOMBRE_BITACORA.match(nombre)
        if not coincidencia:
            fallo(f"{nombre}: el nombre no sigue el patron AAAA-MM-DD-HHMM-slug.md")
            continue

        datos = frontmatter(leer(archivo))
        if datos is None:
            fallo(f"{nombre}: falta el bloque de metadatos inicial")
            continue

        faltantes = [campo for campo in CAMPOS_BITACORA if not datos.get(campo)]
        if faltantes:
            fallo(f"{nombre}: faltan campos {', '.join(faltantes)}")
            continue

        if not RE_FECHA.match(datos["fecha"]):
            fallo(f"{nombre}: fecha invalida ({datos['fecha']}), se espera AAAA-MM-DD HH:MM")
            continue

        if datos["fecha"][:10] != coincidencia.group(1):
            fallo(f"{nombre}: la fecha del frontmatter no coincide con el nombre del archivo")

        if not 0 <= int(datos["fase"]) <= 6:
            fallo(f"{nombre}: fase fuera de rango ({datos['fase']})")

        if datos["tipo"] not in TIPOS_BITACORA:
            fallo(f"{nombre}: tipo desconocido ({datos['tipo']})")

        if len(datos["resumen"]) > 120:
            fallo(f"{nombre}: el resumen supera 120 caracteres")

        entradas.append(datos)

    if entradas:
        ok(f"{len(entradas)} entradas validas")
        ultima = max(entradas, key=lambda e: e["fecha"])
        ok(f"entrada mas reciente: {ultima['fecha']}")
        return entradas, ultima["fecha"]
    return [], ""


def verificar_frescura(fecha_estado: str, fecha_bitacora: str) -> None:
    titulo("4. Frescura del estado")
    if not (fecha_estado and fecha_bitacora):
        fallo("no se pudo comparar la fecha de ESTADO_ACTUAL.md con la bitacora")
        return
    if fecha_estado == fecha_bitacora:
        ok("ESTADO_ACTUAL.md coincide con la ultima entrada de bitacora")
    else:
        fallo(
            "ESTADO_ACTUAL.md esta desactualizado: "
            f"declara {fecha_estado} pero la bitacora llega a {fecha_bitacora}"
        )


def verificar_ids(plan: str, backlog: str, entradas: list[dict[str, str]]) -> None:
    titulo("5. Coherencia de IDs entre plan y backlog")
    ids = sorted(set(RE_ID.findall(plan)))
    faltan = [identificador for identificador in ids if identificador not in backlog]
    if faltan:
        fallo(f"IDs del plan ausentes en el backlog: {', '.join(faltan)}")
    else:
        ok(f"{len(ids)} IDs del plan existen en el backlog")

    invalidos = []
    for entrada in entradas:
        valor = entrada["slice"]
        if valor in {"planificacion", "transversal"}:
            continue
        if not RE_ID.fullmatch(valor):
            invalidos.append(valor)
        elif valor not in plan:
            invalidos.append(f"{valor} (no existe en el plan)")
    if invalidos:
        fallo(f"slices de bitacora invalidos: {', '.join(sorted(set(invalidos)))}")
    else:
        ok("todos los slices de la bitacora existen en el plan")


def verificar_adr(plan: str, estado: str) -> None:
    titulo("6. Decisiones arquitectonicas (ADR)")
    if not ADR_DIR.is_dir():
        fallo("falta el directorio docs/adr")
        return

    archivos = sorted(p for p in ADR_DIR.glob("*.md") if p.name != "README.md")
    mapas: dict[str, Path] = {}
    for archivo in archivos:
        coincidencia = RE_ADR_ARCHIVO.match(archivo.name)
        if not coincidencia:
            fallo(f"{archivo.name}: el nombre no sigue el patron ADR-000-tema.md")
            continue
        mapas[coincidencia.group(1)] = archivo

    referenciados = sorted(set(RE_ADR.findall(plan)))
    if not referenciados:
        fallo("el plan no referencia ningun ADR")
    faltantes = [adr for adr in referenciados if adr not in mapas]
    if faltantes:
        fallo(f"ADRs referenciados sin archivo: {', '.join(faltantes)}")
    else:
        ok(f"{len(referenciados)} ADRs referenciados tienen archivo")

    huerfanos = sorted(set(mapas) - set(referenciados))
    if huerfanos:
        aviso(f"ADRs sin referencia en el plan: {', '.join(huerfanos)}")

    propuestas: list[str] = []
    for adr, archivo in sorted(mapas.items()):
        texto = leer(archivo)
        coincidencia = re.search(r"\*\*Estado:\*\*\s*([^\s—,]+)", texto)
        if not coincidencia:
            fallo(f"{archivo.name}: falta la linea '**Estado:**'")
            continue
        valor = coincidencia.group(1).rstrip(".")
        if valor not in ESTADOS_ADR:
            fallo(f"{archivo.name}: estado desconocido ({valor})")
            continue
        faltantes = [seccion for seccion in SECCIONES_ADR if seccion not in texto]
        if faltantes:
            fallo(f"{archivo.name}: faltan secciones {', '.join(faltantes)}")
        if valor == "Propuesta":
            propuestas.append(f"ADR-{adr}")
        if "**Fecha:**" not in texto:
            fallo(f"{archivo.name}: falta la fecha")

    ok(f"{len(mapas)} archivos de ADR revisados")

    titulo("7. ADRs pendientes declarados en el estado")
    no_listadas = [adr for adr in propuestas if adr not in estado]
    if no_listadas:
        fallo(f"ADRs en estado Propuesta no listados en ESTADO_ACTUAL.md: {', '.join(no_listadas)}")
    elif propuestas:
        ok(f"{len(propuestas)} ADRs en estado Propuesta estan declarados")
    else:
        ok("no quedan ADRs en estado Propuesta")


def verificar_control(plan: str) -> None:
    titulo("8. Tabla de control de avance")
    bloque = plan.split("## 9. Control de avance", 1)
    if len(bloque) != 2:
        fallo("no existe la seccion '## 9. Control de avance'")
        return

    filas = RE_ESCALA.findall(bloque[1])
    fases = {int(fase) for fase, _, _ in filas}
    if fases != set(range(7)):
        encontradas = sorted(fases) or "ninguna"
        fallo(f"la tabla de control debe cubrir las fases 0 a 6, encontradas: {encontradas}")
        return

    for fase, total, hechos in filas:
        if int(hechos) > int(total):
            fallo(f"fase {fase}: hay mas slices hechos ({hechos}) que totales ({total})")
    ok("7 fases presentes y conteos coherentes")


def verificar_enlaces(documentos: list[Path]) -> None:
    titulo("9. Enlaces relativos")
    revisados = 0
    for documento in documentos:
        if not documento.exists():
            continue
        for destino in RE_ENLACE.findall(leer(documento)):
            if destino.startswith(("http://", "https://", "mailto:", "#")):
                continue
            limpio = destino.split("#", 1)[0].split("?", 1)[0]
            if not limpio:
                continue
            revisados += 1
            objetivo = (documento.parent / limpio).resolve()
            if not objetivo.exists():
                fallo(f"{documento.relative_to(RAIZ)}: enlace roto -> {destino}")
    if revisados:
        ok(f"{revisados} enlaces relativos resueltos")
    else:
        aviso("no se encontraron enlaces relativos que revisar")


def autoprueba() -> int:
    """Copia el proyecto a un directorio temporal y comprueba que el verificador
    detecta una inconsistencia introducida a proposito."""
    import shutil
    import subprocess
    import tempfile

    print("Auto-prueba: el verificador debe aprobar el original y rechazar una copia corrupta")
    with tempfile.TemporaryDirectory() as temporal:
        destino = Path(temporal)
        for elemento in ("AGENTS.md", "README.md", "docs", "scripts"):
            origen = RAIZ / elemento
            if origen.is_dir():
                shutil.copytree(origen, destino / elemento, ignore=shutil.ignore_patterns("*.pdf"))
            elif origen.exists():
                shutil.copy2(origen, destino / elemento)

        guion = destino / "scripts" / "verificar_proyecto.py"

        limpio = subprocess.run(
            [sys.executable, str(guion)],
            cwd=destino,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if limpio.returncode == 0:
            print("  [ok]   la copia sin modificar pasa")
        else:
            print("  [FALLA] la copia sin modificar no pasa")
            print(limpio.stdout)
            return 1

        estado = destino / "docs" / "estado" / "ESTADO_ACTUAL.md"
        texto = estado.read_text(encoding="utf-8")
        cabeza, _, cola = texto.partition("## Última actualización")
        cola = re.sub(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", "2000-01-01 00:00", cola, count=1)
        estado.write_text(cabeza + "## Última actualización" + cola, encoding="utf-8")

        corrupto = subprocess.run(
            [sys.executable, str(guion)],
            cwd=destino,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if corrupto.returncode == 1 and "desactualizado" in corrupto.stdout:
            print("  [ok]   detecta una fecha de estado manipulada (codigo 1)")
        else:
            print("  [FALLA] no detecto la manipulacion")
            print(corrupto.stdout)
            return 1

    print()
    print("AUTO-PRUEBA: OK")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if "--autoprueba" in sys.argv[1:]:
        return autoprueba()

    print("Verificando PrismaPME")
    print(f"Raiz: {RAIZ}")

    verificar_archivos()

    estado = leer(ESTADO) if ESTADO.exists() else ""
    fecha_estado = verificar_estado(estado) if estado else ""

    entradas, fecha_bitacora = verificar_bitacora()
    verificar_frescura(fecha_estado, fecha_bitacora)

    if PLAN.exists() and BACKLOG.exists():
        plan = leer(PLAN)
        verificar_ids(plan, leer(BACKLOG), entradas)
        if ADR_DIR.is_dir():
            verificar_adr(plan, estado)
        verificar_control(plan)
    else:
        fallo("falta el plan de ejecucion o el backlog; se omiten comprobaciones de IDs")

    verificar_enlaces([RAIZ / "README.md", RAIZ / "AGENTS.md", ESTADO, ADR_DIR / "README.md"])

    print()
    print("-" * 60)
    if errores:
        print(f"RESULTADO: {len(errores)} error(es), {len(advertencias)} aviso(s)")
        for error in errores:
            print(f"  - {error}")
        return 1
    print(f"RESULTADO: OK ({len(advertencias)} aviso(s))")
    print("La documentacion es consistente y esta al dia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
