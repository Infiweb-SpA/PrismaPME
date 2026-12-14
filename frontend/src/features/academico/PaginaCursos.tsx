import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarCurso,
  crearCurso,
  eliminarCurso,
  listarCursos,
  type Curso,
} from "./api";

type Edicion = { id: string; nombre: string; nivel: string };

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

export function PaginaCursos() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();
  const establecimientoId = seleccionado?.id ?? "";

  const anios = useQuery({
    queryKey: ["anios", establecimientoId],
    queryFn: () => listarAnios(establecimientoId),
    enabled: Boolean(seleccionado),
  });

  const [anioId, setAnioId] = useState<string>("");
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

  const [nombre, setNombre] = useState("");
  const [nivel, setNivel] = useState("");
  const [edicion, setEdicion] = useState<Edicion | null>(null);

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["cursos", establecimientoId, anioId],
    });
  }

  const crear = useMutation({
    mutationFn: () =>
      crearCurso(establecimientoId, {
        anio_escolar_id: anioId,
        nombre,
        nivel,
      }),
    onSuccess: async () => {
      setNombre("");
      setNivel("");
      await refrescar();
    },
  });

  const actualizar = useMutation({
    mutationFn: (datos: Edicion) =>
      actualizarCurso(establecimientoId, datos.id, {
        nombre: datos.nombre,
        nivel: datos.nivel,
      }),
    onSuccess: async () => {
      setEdicion(null);
      await refrescar();
    },
  });

  const eliminar = useMutation({
    mutationFn: (curso: Curso) => eliminarCurso(establecimientoId, curso.id),
    onSuccess: refrescar,
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate();
  }

  function alEliminar(curso: Curso) {
    if (window.confirm(`¿Eliminar el curso «${curso.nombre}»?`)) {
      eliminar.mutate(curso);
    }
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Cursos</h2>
          <p>
            Cada curso pertenece a un año escolar. El nombre es único dentro del año y
            un año cerrado queda en solo lectura.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <div className="rejilla rejilla--dos">
          <section className="tarjeta">
            <h3>Nuevo curso</h3>
            <label className="campo">
              <span>Año escolar</span>
              <select value={anioId} onChange={(evento) => setAnioId(evento.target.value)}>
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
                Este año está cerrado: los cursos no se pueden modificar.
              </p>
            ) : (
              <form className="formulario" onSubmit={alCrear}>
                <label className="campo">
                  <span>Nombre</span>
                  <input
                    value={nombre}
                    onChange={(evento) => setNombre(evento.target.value)}
                    placeholder="1° Medio A"
                    required
                    minLength={2}
                    maxLength={80}
                  />
                </label>
                <label className="campo">
                  <span>Nivel (opcional)</span>
                  <input
                    value={nivel}
                    onChange={(evento) => setNivel(evento.target.value)}
                    placeholder="1° Medio"
                    maxLength={40}
                  />
                </label>
                <Alerta error={crear.error} />
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={crear.isPending || nombre.trim().length < 2}
                >
                  {crear.isPending ? "Creando…" : "Crear curso"}
                </button>
              </form>
            )}
          </section>

          <section className="tarjeta">
            <h3>Cursos del año</h3>
            {cursos.isPending ? <p className="texto-tenue">Cargando…</p> : null}
            <Alerta error={cursos.error} />
            <Alerta error={actualizar.error} />
            <Alerta error={eliminar.error} />

            {cursos.data && cursos.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay cursos en este año.</p>
            ) : null}

            {cursos.data && cursos.data.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Nombre</th>
                    <th>Nivel</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {cursos.data.map((curso) =>
                    edicion?.id === curso.id ? (
                      <tr key={curso.id}>
                        <td>
                          <input
                            aria-label={`Nombre de ${curso.nombre}`}
                            value={edicion.nombre}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, nombre: evento.target.value })
                            }
                          />
                        </td>
                        <td>
                          <input
                            aria-label={`Nivel de ${curso.nombre}`}
                            value={edicion.nivel}
                            onChange={(evento) =>
                              setEdicion({ ...edicion, nivel: evento.target.value })
                            }
                          />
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
                      <tr key={curso.id}>
                        <td>{curso.nombre}</td>
                        <td>{curso.nivel || "—"}</td>
                        <td className="tabla__acciones">
                          {!soloLectura ? (
                            <>
                              <button
                                type="button"
                                className="boton boton--mini boton--secundario"
                                onClick={() =>
                                  setEdicion({
                                    id: curso.id,
                                    nombre: curso.nombre,
                                    nivel: curso.nivel,
                                  })
                                }
                              >
                                Editar
                              </button>
                              <button
                                type="button"
                                className="boton boton--mini"
                                disabled={eliminar.isPending}
                                onClick={() => alEliminar(curso)}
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
