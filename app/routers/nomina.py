from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.rbac import require_module_permission
from app.core.security import constant_time_compare, new_csrf_token
from app.models.core_auth import Usuario
from app.models.nomina import (
    Apoderado,
    Curso,
    Estudiante,
    EstudianteApoderado,
    LogImportacionAppoderado,
    Matricula,
)
from app.services.appoderado_import import (
    ResultadoImportacion,
    generar_plantilla_csv,
    importar_appoderado,
)
from app.services.audit_service import registrar_evento_sesion

router = APIRouter(prefix="/nomina", tags=["nomina"])

nomina_read = require_module_permission("NOMINA", 1)
nomina_write = require_module_permission("NOMINA", 2)

TAMANO_MAXIMO_ARCHIVO = 5 * 1024 * 1024


def _t(request: Request):
    return request.app.state.templates


def _logs_importacion(db: Session, establecimiento_id: int, anio_escolar_id: int) -> list[LogImportacionAppoderado]:
    return (
        db.query(LogImportacionAppoderado)
        .filter(
            LogImportacionAppoderado.establecimiento_id == establecimiento_id,
            LogImportacionAppoderado.anio_escolar_id == anio_escolar_id,
        )
        .order_by(LogImportacionAppoderado.fecha_hora.desc(), LogImportacionAppoderado.id.desc())
        .limit(50)
        .all()
    )


@router.get("")
def listar_nomina(
    request: Request,
    curso_id: str | None = None,
    nivel: str | None = None,
    q_estudiante: str | None = None,
    q_apoderado: str | None = None,
    sep: str | None = None,
    dep=Depends(nomina_read),
    db: Session = Depends(get_db),
):
    ctx = dep["contexto"]
    nivel_acceso = dep["nivel"]

    curso_id_val: int | None = None
    if curso_id and curso_id.strip():
        try:
            curso_id_val = int(curso_id)
        except ValueError:
            curso_id_val = None

    consulta = (
        db.query(Matricula, Estudiante, Curso)
        .join(Estudiante, Matricula.estudiante_id == Estudiante.id)
        .join(Curso, Matricula.curso_id == Curso.id)
        .filter(
            Matricula.anio_escolar_id == ctx.anio_escolar_id,
            Curso.establecimiento_id == ctx.establecimiento_id,
        )
    )
    if curso_id_val:
        consulta = consulta.filter(Matricula.curso_id == curso_id_val)
    if nivel:
        consulta = consulta.filter(Curso.nivel == nivel)
    if q_estudiante and q_estudiante.strip():
        termino = f"%{q_estudiante.strip()}%"
        consulta = consulta.filter(
            or_(
                Estudiante.run.ilike(termino),
                Estudiante.nombres.ilike(termino),
                Estudiante.apellidos.ilike(termino),
                (Estudiante.nombres + " " + Estudiante.apellidos).ilike(termino),
            )
        )
    if q_apoderado and q_apoderado.strip():
        termino = f"%{q_apoderado.strip()}%"
        subconsulta = (
            select(EstudianteApoderado.estudiante_id)
            .join(Apoderado, EstudianteApoderado.apoderado_id == Apoderado.id)
            .where(
                or_(
                    Apoderado.run.ilike(termino),
                    Apoderado.nombres.ilike(termino),
                    Apoderado.apellidos.ilike(termino),
                    (Apoderado.nombres + " " + Apoderado.apellidos).ilike(termino),
                )
            )
        )
        consulta = consulta.filter(Matricula.estudiante_id.in_(subconsulta))
    if sep == "prioritario":
        consulta = consulta.filter(Matricula.es_prioritario_sep.is_(True))
    elif sep == "preferente":
        consulta = consulta.filter(Matricula.es_preferente_sep.is_(True))
    elif sep == "no_sep":
        consulta = consulta.filter(
            Matricula.es_prioritario_sep.is_(False),
            Matricula.es_preferente_sep.is_(False),
        )

    resultados = consulta.order_by(Curso.codigo_curso, Estudiante.apellidos, Estudiante.nombres).all()

    estudiantes_ids = [estudiante.id for _, estudiante, _ in resultados]
    apoderados_por_estudiante: dict[int, list[EstudianteApoderado]] = {}
    if estudiantes_ids:
        relaciones = (
            db.query(EstudianteApoderado)
            .options(joinedload(EstudianteApoderado.apoderado))
            .join(Apoderado, EstudianteApoderado.apoderado_id == Apoderado.id)
            .filter(EstudianteApoderado.estudiante_id.in_(estudiantes_ids))
            .order_by(
                EstudianteApoderado.es_titular.desc(),
                Apoderado.apellidos,
                Apoderado.nombres,
            )
            .all()
        )
        for relacion in relaciones:
            apoderados_por_estudiante.setdefault(relacion.estudiante_id, []).append(relacion)

    filas = [
        {
            "matricula": matricula,
            "estudiante": estudiante,
            "curso": curso,
            "apoderados": apoderados_por_estudiante.get(estudiante.id, []),
        }
        for matricula, estudiante, curso in resultados
    ]

    cursos = (
        db.query(Curso)
        .filter(
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(Curso.codigo_curso)
        .all()
    )
    niveles = [
        fila[0]
        for fila in db.query(Curso.nivel)
        .filter(
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .distinct()
        .order_by(Curso.nivel)
        .all()
    ]

    return _t(request).TemplateResponse(
        request,
        "nomina/list.html",
        {
            "request": request,
            "filas": filas,
            "cursos": cursos,
            "niveles": niveles,
            "filtros": {
                "curso_id": curso_id_val,
                "nivel": nivel or "",
                "q_estudiante": q_estudiante or "",
                "q_apoderado": q_apoderado or "",
                "sep": sep or "",
            },
            "puede_importar": nivel_acceso >= 2,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/importar/plantilla")
def descargar_plantilla(request: Request, dep=Depends(nomina_write)):
    contenido = "\ufeff" + generar_plantilla_csv()
    return Response(
        content=contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="plantilla_appoderado.csv"'},
    )


@router.get("/importar")
def importar_vista(request: Request, dep=Depends(nomina_write), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    logs = _logs_importacion(db, ctx.establecimiento_id, ctx.anio_escolar_id)
    return _t(request).TemplateResponse(
        request,
        "nomina/importar.html",
        {
            "request": request,
            "logs": logs,
            "resultado": None,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/importar")
async def importar_nomina(
    request: Request,
    archivo: UploadFile = File(...),
    csrf_token: str = Form(...),
    dep=Depends(nomina_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    ctx = dep["contexto"]
    usuario: Usuario = dep["user"]
    nombre_archivo = (archivo.filename or "archivo")[:255]
    contenido = await archivo.read()

    if len(contenido) > TAMANO_MAXIMO_ARCHIVO:
        resultado = ResultadoImportacion(
            archivo=nombre_archivo,
            filas=0,
            errores=1,
            detalle_errores=["El archivo supera el tamaño máximo permitido (5 MB)."],
        )
    else:
        resultado = importar_appoderado(
            db,
            archivo_nombre=nombre_archivo,
            contenido=contenido,
            establecimiento_id=ctx.establecimiento_id,
            anio_escolar_id=ctx.anio_escolar_id,
            usuario=usuario,
        )

    descripcion = (
        f"Importó archivo {nombre_archivo} de Appoderado ({resultado.filas} filas, {resultado.errores} errores)"
    )
    registrar_evento_sesion(
        db,
        request,
        accion="IMPORTÓ",
        modulo_codigo="NOMINA",
        descripcion=descripcion,
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    logs = _logs_importacion(db, ctx.establecimiento_id, ctx.anio_escolar_id)
    return _t(request).TemplateResponse(
        request,
        "nomina/importar.html",
        {
            "request": request,
            "logs": logs,
            "resultado": resultado,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )
