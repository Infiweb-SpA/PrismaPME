"""Ingesta de datos de Appoderado: plantillas, previsualización y carga (T4.1)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select

from prismapme.domain.ingesta.appoderado import (
    normalizar_texto,
    validar_asistencia,
    validar_mapeo,
    validar_nota,
)
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.nucleo.rut import normalizar_rut, validar_rut
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    Estudiante,
    IngestaAppoderado,
    PlantillaImportacion,
    RegistroAcademico,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork
from prismapme.infrastructure.ingesta.archivos import leer_tabla


@dataclass(frozen=True)
class FilaPrevisualizada:
    numero: int
    run: str
    estudiante_id: str | None
    estudiante: str | None
    periodo: str
    asignatura: str
    nota: float | None
    asistencia: float | None
    anotacion: str | None
    errores: tuple[str, ...]

    @property
    def valida(self) -> bool:
        return not self.errores


@dataclass(frozen=True)
class VistaPrevia:
    columnas: list[str]
    total_filas: int
    validas: int
    invalidas: int
    filas: list[FilaPrevisualizada]


def _anio(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> AnioEscolar:
    anio = uow.requiere_sesion().scalars(
        select(AnioEscolar).where(
            AnioEscolar.id == anio_escolar_id,
            AnioEscolar.establecimiento_id == establecimiento_id,
        )
    ).first()
    if anio is None:
        raise NoEncontrado("El año escolar no existe en este establecimiento.")
    return anio


def _plantillas(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[PlantillaImportacion]:
    return RepositorioBase(
        PlantillaImportacion, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _plantilla(
    uow: UnitOfWork, establecimiento_id: str, plantilla_id: str
) -> PlantillaImportacion:
    plantilla = _plantillas(uow, establecimiento_id).obtener(plantilla_id)
    if plantilla is None:
        raise NoEncontrado("La plantilla no existe en este establecimiento.")
    return plantilla


def _serializar(mapeo: Mapping[str, str]) -> str:
    return json.dumps(dict(mapeo), ensure_ascii=False, sort_keys=True)


def _leer_mapeo(mapeo: str | Mapping[str, str]) -> dict[str, str]:
    if isinstance(mapeo, str):
        try:
            datos = json.loads(mapeo)
        except json.JSONDecodeError as error:
            raise DatosInvalidos("El mapeo no es un JSON válido.") from error
        if not isinstance(datos, dict):
            raise DatosInvalidos("El mapeo debe ser un objeto JSON.")
        return validar_mapeo({str(k): str(v) for k, v in datos.items()})
    return validar_mapeo(mapeo)


def cargar_mapeo_publico(texto: str) -> dict[str, str]:
    return _leer_mapeo(texto)


def crear_plantilla(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    nombre: str,
    descripcion: str,
    mapeo: Mapping[str, str] | str,
) -> PlantillaImportacion:
    nombre_limpio = normalizar_texto(nombre, campo="nombre", maximo=120)
    descripcion_limpia = normalizar_texto(descripcion, campo="descripción", maximo=2000)
    mapeo_limpio = _leer_mapeo(mapeo)

    repetidas = _plantillas(uow, establecimiento_id).filtrar(nombre=nombre_limpio)
    if repetidas:
        raise Conflicto("Ya existe una plantilla con ese nombre en el establecimiento.")
    return _plantillas(uow, establecimiento_id).agregar(
        PlantillaImportacion(
            nombre=nombre_limpio,
            descripcion=descripcion_limpia,
            mapeo=_serializar(mapeo_limpio),
        )
    )


def listar_plantillas(
    uow: UnitOfWork, *, establecimiento_id: str
) -> list[PlantillaImportacion]:
    return sorted(
        _plantillas(uow, establecimiento_id).listar(limite=500),
        key=lambda plantilla: plantilla.nombre,
    )


def actualizar_plantilla(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    plantilla_id: str,
    nombre: str | None = None,
    descripcion: str | None = None,
    mapeo: Mapping[str, str] | str | None = None,
) -> PlantillaImportacion:
    plantilla = _plantilla(uow, establecimiento_id, plantilla_id)
    if nombre is not None:
        nombre_limpio = normalizar_texto(nombre, campo="nombre", maximo=120)
        repetidas = [
            otra
            for otra in _plantillas(uow, establecimiento_id).filtrar(
                nombre=nombre_limpio
            )
            if otra.id != plantilla.id
        ]
        if repetidas:
            raise Conflicto(
                "Ya existe una plantilla con ese nombre en el establecimiento."
            )
        plantilla.nombre = nombre_limpio
    if descripcion is not None:
        plantilla.descripcion = normalizar_texto(
            descripcion, campo="descripción", maximo=2000
        )
    if mapeo is not None:
        plantilla.mapeo = _serializar(_leer_mapeo(mapeo))
    uow.requiere_sesion().flush()
    return plantilla


def eliminar_plantilla(
    uow: UnitOfWork, *, establecimiento_id: str, plantilla_id: str
) -> PlantillaImportacion:
    plantilla = _plantilla(uow, establecimiento_id, plantilla_id)
    _plantillas(uow, establecimiento_id).eliminar(plantilla)
    return plantilla


def columnas_de_archivo(nombre_archivo: str, contenido: bytes) -> list[str]:
    cabeceras, _ = leer_tabla(nombre_archivo, contenido)
    return cabeceras


def _estudiantes_por_run(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> dict[str, Estudiante]:
    estudiantes = uow.requiere_sesion().scalars(
        select(Estudiante).where(
            Estudiante.establecimiento_id == establecimiento_id,
            Estudiante.anio_escolar_id == anio_escolar_id,
        )
    )
    return {estudiante.run: estudiante for estudiante in estudiantes}


def _procesar_filas(
    *,
    nombre_archivo: str,
    contenido: bytes,
    mapeo: Mapping[str, str],
    estudiantes: Mapping[str, Estudiante],
) -> VistaPrevia:
    cabeceras, filas = leer_tabla(nombre_archivo, contenido)
    faltantes = sorted(
        {columna for columna in mapeo.values() if columna not in cabeceras}
    )
    if faltantes:
        raise DatosInvalidos(
            f"El archivo no contiene las columnas mapeadas: {', '.join(faltantes)}."
        )

    resultado: list[FilaPrevisualizada] = []
    for indice, fila in enumerate(filas, start=2):
        valores = {
            campo: (fila.get(columna) or "") for campo, columna in mapeo.items()
        }
        if all(valor.strip() == "" for valor in valores.values()):
            continue
        errores: list[str] = []

        run_texto = valores.get("run", "").strip()
        run_normalizado = ""
        estudiante: Estudiante | None = None
        if not validar_rut(run_texto):
            errores.append("El RUN no es válido.")
        else:
            run_normalizado = normalizar_rut(run_texto)
            estudiante = estudiantes.get(run_normalizado)
            if estudiante is None:
                errores.append("No existe un estudiante con ese RUN en el año.")

        try:
            periodo = (
                normalizar_texto(valores.get("periodo"), campo="periodo", maximo=50)
                or "General"
            )
        except DatosInvalidos as error:
            errores.append(error.detalle)
            periodo = ""

        try:
            asignatura = normalizar_texto(
                valores.get("asignatura"), campo="asignatura", maximo=80
            )
        except DatosInvalidos as error:
            errores.append(error.detalle)
            asignatura = ""

        try:
            anotacion_limpia = normalizar_texto(
                valores.get("anotacion"), campo="anotación", maximo=1000
            )
            anotacion: str | None = anotacion_limpia or None
        except DatosInvalidos as error:
            errores.append(error.detalle)
            anotacion = None

        try:
            nota = validar_nota(valores.get("nota"))
        except DatosInvalidos as error:
            errores.append(error.detalle)
            nota = None

        try:
            asistencia = validar_asistencia(valores.get("asistencia"))
        except DatosInvalidos as error:
            errores.append(error.detalle)
            asistencia = None

        if nota is not None and not asignatura:
            errores.append("La nota requiere una asignatura.")
        if nota is None and asistencia is None and anotacion is None:
            errores.append("La fila no tiene nota, asistencia ni anotación.")

        resultado.append(
            FilaPrevisualizada(
                numero=indice,
                run=run_normalizado or run_texto,
                estudiante_id=estudiante.id if estudiante else None,
                estudiante=(
                    f"{estudiante.apellidos}, {estudiante.nombres}"
                    if estudiante
                    else None
                ),
                periodo=periodo or "General",
                asignatura=asignatura,
                nota=nota,
                asistencia=asistencia,
                anotacion=anotacion,
                errores=tuple(errores),
            )
        )

    validas = sum(1 for fila in resultado if fila.valida)
    return VistaPrevia(
        columnas=cabeceras,
        total_filas=len(resultado),
        validas=validas,
        invalidas=len(resultado) - validas,
        filas=resultado,
    )


def previsualizar(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre_archivo: str,
    contenido: bytes,
    mapeo: Mapping[str, str] | str,
) -> VistaPrevia:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    mapeo_limpio = _leer_mapeo(mapeo)
    return _procesar_filas(
        nombre_archivo=nombre_archivo,
        contenido=contenido,
        mapeo=mapeo_limpio,
        estudiantes=_estudiantes_por_run(uow, establecimiento_id, anio.id),
    )


def confirmar_importacion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre_archivo: str,
    contenido: bytes,
    mapeo: Mapping[str, str] | str,
    creada_por_id: str,
    plantilla_id: str | None = None,
) -> IngestaAppoderado:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    mapeo_limpio = _leer_mapeo(mapeo)
    if plantilla_id is not None:
        _plantilla(uow, establecimiento_id, plantilla_id)

    vista = _procesar_filas(
        nombre_archivo=nombre_archivo,
        contenido=contenido,
        mapeo=mapeo_limpio,
        estudiantes=_estudiantes_por_run(uow, establecimiento_id, anio.id),
    )
    if vista.total_filas == 0:
        raise DatosInvalidos("El archivo no tiene filas para importar.")
    if vista.invalidas > 0:
        raise DatosInvalidos(
            f"Hay {vista.invalidas} fila(s) inválida(s). Corrígelas antes de guardar."
        )

    sesion = uow.requiere_sesion()
    nombre_limpio = Path(nombre_archivo.replace("\\", "/")).name[:255] or "archivo"
    ingesta = IngestaAppoderado(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        plantilla_id=plantilla_id,
        creada_por_id=creada_por_id,
        nombre_archivo=nombre_limpio,
        mapeo=_serializar(mapeo_limpio),
        total_filas=vista.total_filas,
        registros_creados=vista.validas,
    )
    sesion.add(ingesta)
    sesion.flush()

    for fila in vista.filas:
        assert fila.estudiante_id is not None
        sesion.add(
            RegistroAcademico(
                establecimiento_id=establecimiento_id,
                anio_escolar_id=anio.id,
                ingesta_id=ingesta.id,
                estudiante_id=fila.estudiante_id,
                periodo=fila.periodo,
                asignatura=fila.asignatura,
                nota=fila.nota,
                asistencia=fila.asistencia,
                anotacion=fila.anotacion,
            )
        )
    sesion.flush()
    return ingesta


def listar_ingestas(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str | None = None
) -> list[IngestaAppoderado]:
    sentencia = select(IngestaAppoderado).where(
        IngestaAppoderado.establecimiento_id == establecimiento_id
    )
    if anio_escolar_id is not None:
        sentencia = sentencia.where(IngestaAppoderado.anio_escolar_id == anio_escolar_id)
    return list(
        uow.requiere_sesion().scalars(
            sentencia.order_by(IngestaAppoderado.creado_en.desc())
        )
    )


def listar_registros(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    estudiante_id: str | None = None,
) -> list[RegistroAcademico]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = select(RegistroAcademico).where(
        RegistroAcademico.establecimiento_id == establecimiento_id,
        RegistroAcademico.anio_escolar_id == anio.id,
    )
    if estudiante_id is not None:
        sentencia = sentencia.where(RegistroAcademico.estudiante_id == estudiante_id)
    return list(
        uow.requiere_sesion().scalars(
            sentencia.order_by(RegistroAcademico.creado_en, RegistroAcademico.periodo)
        )
    )
