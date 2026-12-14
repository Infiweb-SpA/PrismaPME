import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarEstudiante,
  crearEstudiante,
  eliminarEstudiante,
  listarCursos,
  listarEstudiantes,
  type Estudiante,
} from "./api";

type Edicion = {
  id: string;
  run: string;
  nombres: string;
  apellidos: string;
  curso_id: string;
};

function mensajeDeError(error: unknown): string | null {
  if (!error) {
    return null;
  }
  if (error instanceof ErrorApi) {
    return `${error.message}. ${error.detalle}`;
  }
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

function Alerta({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) {
    return null;
  }
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
}

export function PaginaEstudiantes() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();
  const establecimientoId = seleccionado?.id ?? "";

  const anios = useQuery({
    queryKey: ["anios", establecimientoId],
    queryFn: () => listarAnios(establecimientoId),
    enabled: Boolean(seleccionado),
  });

  const [anioId, setAnioId] = useState("");
  useEffect(() => {
    if (anioId || !anios.data?.length) {
      return;
    }
    const activo = anios.data.find((anio) => anio.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);

  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const cursos = useQuery({
    queryKey: ["cursos", establecimientoId, anioId],
    queryFn: () => listarCursos(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaCursos = cursos.data ?? [];
  const nombreCurso = (cursoId: string) =>
    listaCursos.find((curso) => curso.id === cursoId)?.nombre ?? "—";

  const estudiantes = useQuery({
    queryKey: ["estudiantes", establecimientoId, anioId],
    queryFn: () => listarEstudiantes(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [cursoId, setCursoId] = useState("");
  const [run, setRun] = useState("");
  const [nombres, setNombres] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [edicion, setEdicion] = useState<Edicion | null>(null);

  useEffect(() => {
    if (!cursoId && listaCursos.length > 0) {
      setCursoId(listaCursos[0].id);
    }
  }, [cursoId, listaCursos]);

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["estudiantes", establecimientoId, anioId],
    });
  }

  const crear = useMutation({
    mutationFn: () =>
      crearEstudiante(establecimientoId, {
        anio_escolar_id: anioId,
        curso_id: cursoId,
        run,
        nombres,
        apellidos,
      }),
    onSuccess: async () => {
      setRun("");
      setNombres("");
      setApellidos("");
      await refrescar();
    },
  });

  const actualizar = useMutation({
    mutationFn: (datos: Edicion) =>
      actualizarEstudiante(establecimientoId, datos.id, {
        run: datos.run,
        nombres: datos.nombres,
        apellidos: datos.apellidos,
        curso_id: datos.curso_id,
      }),
    onSuccess: async () => {
      setEdicion(null);
      await refrescar();
    },
  });

  const eliminar = useMutation({
    mutationFn: (estudiante: Estudiante) =>
      eliminarEstudiante(establecimientoId, estudiante.id),
    onSuccess: refrescar,
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate();
  }

  function alEliminar(estudiante: Estudiante) {
    const nombre = `${estudiante.nombres} ${estudiante.apellidos}`;
    if (window.confirm(`¿Eliminar a ${nombre} de la nómina?`)) {
      eliminar.mutate(estudiante);
    }
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Estudiantes</h2>
          <p>
            Nómina del año escolar por curso. El RUN se valida con módulo 11 y es
            único dentro del año.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <div className="rejilla rejilla--dos">
          <section className="tarjeta">
            <h3>Nuevo estudiante</h3>
            <label className="campo">
              <span>Año escolar</span>
              <select
                value={anioId}
                onChange={(evento) => {
                  setAnioId(evento.target.value);
                  setCursoId("");
                }}
              >
                {(anios.data ?? []).map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.nombre}
                    {item.estado === "CERRADO" ? " (cerrado)" : ""}
                  </option>
                ))}
              </select>
            </label>

            {soloLectura ? (
              <p className="alerta alerta--info">
                Este año está cerrado: la nómina no se puede modificar.
              </p>
            ) : listaCursos.length === 0 ? (
              <p className="alerta alerta--info">
                Primero crea un curso en este año para poder agregar estudiantes.
              </p>
            ) : (
              <form className="formulario" onSubmit={alCrear}>
                <label className="campo">
                  <span>Curso</span>
                  <select
                    value={cursoId}
                    onChange={(evento) => setCursoId(evento.target.value)}
                  >
                    {listaCursos.map((curso) => (
                      <option key={curso.id} value={curso.id}>
                        {curso.nombre}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>RUN</span>
                  <input
                    value={run}
                    onChange={(evento) => setRun(evento.target.value)}
                    placeholder="12.345.678-5"
                    required
                  />
                </label>
                <label className="campo">
                  <span>Nombres</span>
                  <input
                    value={nombres}
                    onChange={(evento) => setNombres(evento.target.value)}
                    placeholder="Ana María"
                    required
                    minLength={2}
                  />
                </label>
                <label className="campo">
                  <span>Apellidos</span>
                  <input
                    value={apellidos}
                    onChange={(evento) => setApellidos(evento.target.value)}
                    placeholder="Pérez Soto"
                    required
                    minLength={2}
                  />
                </label>
                <Alerta error={crear.error} />
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={crear.isPending}
                >
                  {crear.isPending ? "Agregando…" : "Agregar estudiante"}
                </button>
              </form>
            )}
          </section>

          <section className="tarjeta">
            <h3>Nómina del año</h3>
            {estudiantes.isPending ? <p className="texto-tenue">Cargando…</p> : null}
            <Alerta error={estudiantes.error} />
            <Alerta error={actualizar.error} />
            <Alerta error={eliminar.error} />

            {estudiantes.data && estudiantes.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay estudiantes en este año.</p>
            ) : null}

            {estudiantes.data && estudiantes.data.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>RUN</th>
                    <th>Nombre</th>
                    <th>Curso</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {estudiantes.data.map((estudiante) =>
                    edicion?.id === estudiante.id ? (
                      <tr key={estudiante.id}>
                        <td>
                          <input
                            aria-label={`RUN de ${estudiante.nombres} ${estudiante.apellidos}`}
                            value={edicion.run}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, run: evento.target.value })
                            }
                          />
                        </td>
                        <td>
                          <input
                            aria-label={`Nombres de ${estudiante.nombres} ${estudiante.apellidos}`}
                            value={edicion.nombres}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, nombres: evento.target.value })
                            }
                          />
                          <input
                            aria-label={`Apellidos de ${estudiante.nombres} ${estudiante.apellidos}`}
                            value={edicion.apellidos}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, apellidos: evento.target.value })
                            }
                          />
                        </td>
                        <td>
                          <select
                            aria-label={`Curso de ${estudiante.nombres} ${estudiante.apellidos}`}
                            value={edicion.curso_id}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, curso_id: evento.target.value })
                            }
                          >
                            {listaCursos.map((curso) => (
                              <option key={curso.id} value={curso.id}>
                                {curso.nombre}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="tabla__acciones">
                          <button
                            type="button"
                            className="boton boton--mini boton--primario"
                            disabled={actualizar.isPending}
                            onClick={() => actualizar.mutate(edicion)}
                          >
                            Guardar
                          </button>
                          <button
                            type="button"
                            className="boton boton--mini boton--fantasma"
                            onClick={() => setEdicion(null)}
                          >
                            Cancelar
                          </button>
                        </td>
                      </tr>
                    ) : (
                      <tr key={estudiante.id}>
                        <td>{estudiante.run}</td>
                        <td>
                          {estudiante.apellidos}, {estudiante.nombres}
                        </td>
                        <td>{nombreCurso(estudiante.curso_id)}</td>
                        <td className="tabla__acciones">
                          {!soloLectura ? (
                            <>
                              <button
                                type="button"
                                className="boton boton--mini boton--secundario"
                                onClick={() =>
                                  setEdicion({
                                    id: estudiante.id,
                                    run: estudiante.run,
                                    nombres: estudiante.nombres,
                                    apellidos: estudiante.apellidos,
                                    curso_id: estudiante.curso_id,
                                  })
                                }
                              >
                                Editar
                              </button>
                              <button
                                type="button"
                                className="boton boton--mini"
                                disabled={eliminar.isPending}
                                onClick={() => alEliminar(estudiante)}
                              >
                                Eliminar
                              </button>
                            </>
                          ) : (
                            <span className="texto-tenue">Solo lectura</span>
                          )}
                        </td>
                      </tr>
                    ),
                  )}
                </tbody>
              </table>
            ) : null}
          </section>
        </div>
      )}
    </div>
  );
}
