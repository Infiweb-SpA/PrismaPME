import re

from app.models.core_auth import Usuario
from app.models.nomina import Curso, Estudiante, Matricula
from app.models.pme import CatalogoEstandar, PmeAccion, PmeEstandarSeleccionado, TallerSalida
from app.models.talleres import InstrumentoEvaluacion, TallerResultado
from app.services.appoderado_import import calcular_dv


def _login(client, email: str = "utp@pme.cl"):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": email,
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)


def _csrf(client, path: str) -> str:
    r = client.get(path)
    return re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)


def _run(cuerpo: str) -> str:
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _crear_accion(db_session, nombre: str = "Acción Taller") -> PmeAccion:
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1,
        anio_escolar_id=1,
        anio_ciclo_pme=1,
        estandar_id=estandar.id,
    )
    db_session.add(seleccion)
    db_session.flush()
    accion = PmeAccion(estandar_seleccionado_id=seleccion.id, nombre=nombre, estado="EN_CURSO")
    db_session.add(accion)
    db_session.commit()
    return accion


def _crear_curso_estudiantes(db_session, codigo: str = "4A", runs: tuple[str, str] = ("12345678", "11111111")):
    curso = Curso(
        establecimiento_id=1,
        anio_escolar_id=1,
        codigo_curso=codigo,
        nivel="4° Básico",
        letra=codigo[-1],
    )
    db_session.add(curso)
    db_session.flush()
    estudiantes = []
    for i, cuerpo in enumerate(runs):
        estudiante = Estudiante(
            run=_run(cuerpo),
            nombres=f"Estudiante {i + 1}",
            apellidos=f"Apellido {i + 1}",
            estado_matricula="REGULAR",
        )
        db_session.add(estudiante)
        db_session.flush()
        db_session.add(
            Matricula(
                estudiante_id=estudiante.id,
                curso_id=curso.id,
                anio_escolar_id=1,
                numero_lista=i + 1,
            )
        )
        estudiantes.append(estudiante)
    db_session.commit()
    return curso, estudiantes


def test_talleres_flujo_completo_crea_instrumento_valida_y_registra_resultados(client, db_session):
    _login(client)
    accion = _crear_accion(db_session)
    curso, estudiantes = _crear_curso_estudiantes(db_session)
    utp = db_session.query(Usuario).filter_by(email="utp@pme.cl").first()

    r = client.get("/talleres")
    assert r.status_code == 200
    assert "Talleres e Instrumentos" in r.text
    assert "Aún no hay talleres" in r.text

    csrf = _csrf(client, "/talleres")
    r = client.post(
        "/talleres",
        data={
            "csrf_token": csrf,
            "pme_accion_id": str(accion.id),
            "tipo": "TALLER",
            "nombre": "Taller de lectura",
            "descripcion": "Sesiones semanales",
            "curso_id": str(curso.id),
            "docente_id": str(utp.id),
            "fecha_inicio": "2026-03-01",
            "fecha_termino": "2026-03-10",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    taller = db_session.query(TallerSalida).first()
    assert taller is not None
    assert taller.nombre == "Taller de lectura"
    assert taller.descripcion == "Sesiones semanales"
    assert taller.curso_id == curso.id
    assert taller.docente_id == utp.id
    assert r.headers["location"] == f"/talleres/{taller.id}?guardado=1"

    r = client.get(f"/talleres/{taller.id}")
    assert r.status_code == 200
    assert "Taller de lectura" in r.text
    assert "Instrumentos de evaluación" in r.text

    csrf = _csrf(client, f"/talleres/{taller.id}")
    r = client.post(
        f"/talleres/{taller.id}/instrumentos",
        data={
            "csrf_token": csrf,
            "nombre": "Rúbrica oral",
            "tipo": "RUBRICA",
            "habilidades": "Expresión oral",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    instrumento = db_session.query(InstrumentoEvaluacion).first()
    assert instrumento is not None
    assert instrumento.estado_validacion == "BORRADOR"
    assert instrumento.habilidades == "Expresión oral"

    csrf = _csrf(client, f"/talleres/{taller.id}")
    r = client.post(
        f"/talleres/instrumentos/{instrumento.id}/validar",
        data={
            "csrf_token": csrf,
            "taller_id": str(taller.id),
            "estado": "VALIDADO",
            "retroalimentacion_utp": "Instrumento pertinente",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    instrumento = db_session.get(InstrumentoEvaluacion, instrumento.id)
    assert instrumento is not None
    assert instrumento.estado_validacion == "VALIDADO"
    assert instrumento.retroalimentacion_utp == "Instrumento pertinente"

    csrf = _csrf(client, f"/talleres/{taller.id}")
    r = client.post(
        f"/talleres/{taller.id}/resultados",
        data={
            "csrf_token": csrf,
            "instrumento_id": str(instrumento.id),
            "estudiante_id": str(estudiantes[0].id),
            "nota": "6,5",
            "nivel_logro": "Cumplidor",
            "asistencia": "PRESENTE",
            "habilidades_json": '{"oral": "logrado"}',
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    resultado = db_session.query(TallerResultado).first()
    assert resultado is not None
    assert resultado.nota == 6.5
    assert resultado.nivel_logro == "Cumplidor"
    assert resultado.asistencia == "PRESENTE"
    assert resultado.habilidades_json == '{"oral": "logrado"}'

    # Actualiza el mismo resultado sin duplicarlo.
    csrf = _csrf(client, f"/talleres/{taller.id}")
    r = client.post(
        f"/talleres/{taller.id}/resultados",
        data={
            "csrf_token": csrf,
            "instrumento_id": str(instrumento.id),
            "estudiante_id": str(estudiantes[0].id),
            "nota": "5.0",
            "nivel_logro": "",
            "asistencia": "",
            "habilidades_json": "",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    assert db_session.query(TallerResultado).count() == 1
    resultado = db_session.query(TallerResultado).first()
    assert resultado is not None and resultado.nota == 5.0
    assert resultado.asistencia is None and resultado.nivel_logro is None

    r = client.get(f"/talleres/{taller.id}")
    assert "Estudiante 1" in r.text
    assert "Rúbrica oral" in r.text

    r = client.get(f"/talleres/{taller.id}/resultados/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert _run("12345678") in r.text
    assert "Rúbrica oral" in r.text

    r = client.get("/talleres")
    assert "Taller de lectura" in r.text
    r = client.get("/talleres/9999")
    assert r.status_code == 404
    r = client.get("/talleres/9999/resultados/export")
    assert r.status_code == 404


def test_talleres_validaciones_y_errores(client, db_session):
    _login(client)
    accion = _crear_accion(db_session)
    curso, estudiantes = _crear_curso_estudiantes(db_session)
    curso_b, estudiantes_b = _crear_curso_estudiantes(db_session, codigo="4B", runs=("22222222",))
    assert curso_b is not None and estudiantes_b

    csrf = _csrf(client, "/talleres")

    def _post_taller(**overrides):
        data = {
            "csrf_token": csrf,
            "pme_accion_id": str(accion.id),
            "tipo": "TALLER",
            "nombre": "Taller válido",
            "curso_id": str(curso.id),
            "fecha_inicio": "2026-03-01",
            "fecha_termino": "2026-03-10",
        }
        data.update(overrides)
        return client.post("/talleres", data=data, follow_redirects=False)

    for valor in ("", "abc"):
        r = _post_taller(pme_accion_id=valor)
        assert r.status_code == 400 and "acción PME válida" in r.text
    r = _post_taller(pme_accion_id="9999")
    assert r.status_code == 400 and "no pertenece al contexto" in r.text
    r = _post_taller(tipo="OTRO")
    assert r.status_code == 400 and "Tipo de taller/salida inválido" in r.text
    r = _post_taller(nombre="")
    assert r.status_code == 400 and "nombre del taller/salida es obligatorio" in r.text
    r = _post_taller(fecha_inicio="mala")
    assert r.status_code == 400 and "Fecha inválida" in r.text
    r = _post_taller(fecha_inicio="2026-06-01", fecha_termino="2026-05-01")
    assert r.status_code == 400 and "fecha de término" in r.text
    r = _post_taller(curso_id="9999")
    assert r.status_code == 400 and "Curso inválido" in r.text
    r = _post_taller(curso_id="abc")
    assert r.status_code == 400 and "Número inválido" in r.text
    r = _post_taller(docente_id="9999")
    assert r.status_code == 400 and "Docente inválido" in r.text
    r = _post_taller(docente_id="abc")
    assert r.status_code == 400 and "Número inválido" in r.text

    r = _post_taller()
    assert r.status_code == 303
    taller = db_session.query(TallerSalida).first()
    assert taller is not None

    csrf = _csrf(client, f"/talleres/{taller.id}")
    r = client.post(
        f"/talleres/{taller.id}/instrumentos",
        data={"csrf_token": csrf, "nombre": "", "tipo": "RUBRICA"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "nombre del instrumento es obligatorio" in r.text
    r = client.post(
        f"/talleres/{taller.id}/instrumentos",
        data={"csrf_token": csrf, "nombre": "Instrumento", "tipo": "OTRO"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Tipo de instrumento inválido" in r.text
    r = client.post(
        "/talleres/9999/instrumentos",
        data={"csrf_token": csrf, "nombre": "X", "tipo": "RUBRICA"},
        follow_redirects=False,
    )
    assert r.status_code == 404

    # Crea instrumento y prueba validaciones del resultado.
    r = client.post(
        f"/talleres/{taller.id}/instrumentos",
        data={"csrf_token": csrf, "nombre": "Pauta", "tipo": "PAUTA"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    instrumento = db_session.query(InstrumentoEvaluacion).first()
    assert instrumento is not None

    csrf = _csrf(client, f"/talleres/{taller.id}")

    def _post_resultado(**overrides):
        data = {
            "csrf_token": csrf,
            "instrumento_id": str(instrumento.id),
            "estudiante_id": str(estudiantes[0].id),
            "nota": "6.0",
        }
        data.update(overrides)
        return client.post(f"/talleres/{taller.id}/resultados", data=data, follow_redirects=False)

    r = _post_resultado(instrumento_id="")
    assert r.status_code == 400 and "instrumento válido" in r.text
    r = _post_resultado(instrumento_id="9999")
    assert r.status_code == 400 and "no pertenece al contexto" in r.text
    r = _post_resultado(estudiante_id="")
    assert r.status_code == 400 and "estudiante válido" in r.text
    r = _post_resultado(estudiante_id="9999")
    assert r.status_code == 400 and "no pertenece al establecimiento" in r.text
    r = _post_resultado(estudiante_id=str(estudiantes_b[0].id))
    assert r.status_code == 400 and "no pertenece al curso del taller" in r.text
    r = _post_resultado(nota="abc")
    assert r.status_code == 400 and "debe ser numérico" in r.text
    r = _post_resultado(nota="8")
    assert r.status_code == 400 and "entre 1.0 y 7.0" in r.text
    r = _post_resultado(asistencia="VOLO")
    assert r.status_code == 400 and "asistencia inválido" in r.text
    r = _post_resultado(habilidades_json="no-json")
    assert r.status_code == 400 and "JSON válido" in r.text
    r = client.post(
        "/talleres/9999/resultados",
        data={"csrf_token": csrf, "instrumento_id": "1", "estudiante_id": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 404

    # Validaciones de validación de instrumento.
    r = client.post(
        "/talleres/instrumentos/9999/validar",
        data={"csrf_token": csrf, "taller_id": str(taller.id), "estado": "VALIDADO"},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = client.post(
        f"/talleres/instrumentos/{instrumento.id}/validar",
        data={"csrf_token": csrf, "taller_id": "abc", "estado": "VALIDADO"},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = client.post(
        f"/talleres/instrumentos/{instrumento.id}/validar",
        data={"csrf_token": csrf, "taller_id": "9999", "estado": "VALIDADO"},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = client.post(
        f"/talleres/instrumentos/{instrumento.id}/validar",
        data={"csrf_token": csrf, "taller_id": str(taller.id), "estado": "OTRO"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Estado de validación inválido" in r.text

    # Taller sin curso acepta cualquier estudiante del contexto.
    csrf = _csrf(client, "/talleres")
    r = _post_taller(nombre="Taller general", curso_id="", docente_id="")
    assert r.status_code == 303
    taller2 = db_session.query(TallerSalida).filter_by(nombre="Taller general").first()
    assert taller2 is not None and taller2.curso_id is None


def test_talleres_solo_lectura_y_csrf(client, db_session):
    _login(client, "sostenedor@pme.cl")
    accion = _crear_accion(db_session)
    r = client.get("/talleres")
    assert r.status_code == 200
    assert "Nuevo taller o salida pedagógica" not in r.text
    assert "Talleres e Instrumentos" in r.text
    r = client.post(
        "/talleres",
        data={"csrf_token": "invalido", "pme_accion_id": str(accion.id), "nombre": "No permitido"},
        follow_redirects=False,
    )
    assert r.status_code == 403
    r = client.post(
        "/talleres",
        data={"csrf_token": "invalido", "pme_accion_id": str(accion.id), "nombre": "No permitido"},
        follow_redirects=False,
    )
    assert r.status_code == 403
    utp = db_session.query(Usuario).filter_by(email="utp@pme.cl").first()
    assert utp is not None
