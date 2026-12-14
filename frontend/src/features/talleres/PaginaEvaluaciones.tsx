import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarEstudiantes } from "../academico/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  crearEvaluacion,
  evaluarEstudiante,
  listarEvaluaciones,
  listarInstrumentos,
  listarTalleres,
  obtenerEvaluacion,
  obtenerVersionInstrumento,
  type Evaluacion,
  type Instrumento,
  type VersionResumen,
} from "./api";

function mensajeDeError(error: unknown): string | null {
  if (!error) return null;
  if (error instanceof ErrorApi) return `${error.message}. ${error.detalle}`;
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

function Alerta({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) return null;
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
}

export function PaginaEvaluaciones() {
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
    if (anioId || !anios.data?.length) return;
    const activo = anios.data.find((anio) => anio.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);
  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const talleres = useQuery({
    queryKey: ["talleres", establecimientoId, anioId],
    queryFn: () => listarTalleres(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaTalleres = talleres.data ?? [];
  const [tallerId, setTallerId] = useState("");
  useEffect(() => {
    if (tallerId && listaTalleres.some((t) => t.id === tallerId)) return;
    setTallerId(listaTalleres[0]?.id ?? "");
  }, [listaTalleres, tallerId]);

  const instrumentos = useQuery({
    queryKey: ["instrumentos", establecimientoId, tallerId],
    queryFn: () => listarInstrumentos(establecimientoId, tallerId),
    enabled: Boolean(seleccionado && tallerId),
  });
  const versionesValidadas: { instrumento: Instrumento; version: VersionResumen }[] = [];
  for (const instrumento of instrumentos.data ?? []) {
    for (const version of instrumento.versiones) {
      if (version.estado === "VALIDADO") {
        versionesValidadas.push({ instrumento, version });
      }
    }
  }
  const [versionId, setVersionId] = useState("");
  useEffect(() => {
    if (versionId && versionesValidadas.some((v) => v.version.id === versionId)) return;
    setVersionId(versionesValidadas[0]?.version.id ?? "");
  }, [versionesValidadas, versionId]);
  const seleccionVersion =
    versionesValidadas.find((v) => v.version.id === versionId) ?? null;

  const evaluaciones = useQuery({
    queryKey: ["evaluaciones", establecimientoId, tallerId],
    queryFn: () => listarEvaluaciones(establecimientoId, tallerId),
    enabled: Boolean(seleccionado && tallerId),
  });
  const evaluacion: Evaluacion | null =
    (evaluaciones.data ?? []).find((item) => item.version_id === versionId) ?? null;

  const detalle = useQuery({
    queryKey: ["evaluacion", establecimientoId, evaluacion?.id],
    queryFn: () => obtenerEvaluacion(establecimientoId, evaluacion?.id ?? ""),
    enabled: Boolean(seleccionado && evaluacion),
  });

  const versionDetalle = useQuery({
    queryKey: ["version-instrumento", establecimientoId, seleccionVersion?.instrumento.id, versionId],
    queryFn: () =>
      obtenerVersionInstrumento(
        establecimientoId,
        seleccionVersion?.instrumento.id ?? "",
        versionId,
      ),
    enabled: Boolean(seleccionado && seleccionVersion),
  });

  const estudiantes = useQuery({
    queryKey: ["estudiantes", establecimientoId, anioId],
    queryFn: () => listarEstudiantes(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaEstudiantes = estudiantes.data ?? [];
  const [estudianteId, setEstudianteId] = useState("");
  useEffect(() => {
    if (estudianteId && listaEstudiantes.some((e) => e.id === estudianteId)) return;
    setEstudianteId(listaEstudiantes[0]?.id ?? "");
  }, [listaEstudiantes, estudianteId]);

  const [puntajes, setPuntajes] = useState<Record<string, number>>({});
  const [niveles, setNiveles] = useState<Record<string, string>>({});
  useEffect(() => {
    if (!versionDetalle.data) return;
    const iniciales: Record<string, number> = {};
    const nivelesIniciales: Record<string, string> = {};
    for (const criterio of versionDetalle.data.criterios) {
      iniciales[criterio.id] = 0;
      nivelesIniciales[criterio.id] = criterio.niveles[0]?.id ?? "";
    }
    setPuntajes(iniciales);
    setNiveles(nivelesIniciales);
  }, [versionDetalle.data]);

  function refrescar(clave: readonly unknown[]) {
    return consultas.invalidateQueries({ queryKey: clave });
  }

  const nuevaEvaluacion = useMutation({
    mutationFn: () =>
      crearEvaluacion(establecimientoId, tallerId, {
        version_id: versionId,
        fecha: new Date().toISOString().slice(0, 10),
      }),
    onSuccess: () => refrescar(["evaluaciones", establecimientoId, tallerId]),
  });

  const evaluar = useMutation({
    mutationFn: () => {
      const esRubrica = seleccionVersion?.instrumento.tipo === "RUBRICA";
      return evaluarEstudiante(establecimientoId, evaluacion?.id ?? "", {
        estudiante_id: estudianteId,
        resultados: (versionDetalle.data?.criterios ?? []).map((criterio) =>
          esRubrica
            ? { criterio_id: criterio.id, nivel_id: niveles[criterio.id] }
            : { criterio_id: criterio.id, puntaje: Number(puntajes[criterio.id]) || 0 },
        ),
      });
    },
    onSuccess: async () => {
      await refrescar(["evaluacion", establecimientoId, evaluacion?.id]);
    },
  });

  function alEvaluar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    evaluar.mutate();
  }

  const tipoInstrumento = seleccionVersion?.instrumento.tipo ?? "CHECKLIST";

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Evaluaciones</h2>
          <p>
            Evaluación por habilidades con una versión validada del instrumento y
            cálculo automático del porcentaje de logro.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <>
          <section className="tarjeta">
            <div className="rejilla rejilla--dos">
              <label className="campo">
                <span>Año escolar</span>
                <select
                  value={anioId}
                  onChange={(evento) => {
                    setAnioId(evento.target.value);
                    setTallerId("");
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
              <label className="campo">
                <span>Taller o salida</span>
                <select
                  value={tallerId}
                  onChange={(evento) => setTallerId(evento.target.value)}
                >
                  {listaTalleres.map((taller) => (
                    <option key={taller.id} value={taller.id}>
                      {taller.nombre}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label className="campo">
              <span>Instrumento validado</span>
              <select
                value={versionId}
                onChange={(evento) => setVersionId(evento.target.value)}
              >
                {versionesValidadas.map(({ instrumento, version }) => (
                  <option key={version.id} value={version.id}>
                    {instrumento.nombre} · v{version.numero}
                  </option>
                ))}
              </select>
            </label>
            {tallerId && versionesValidadas.length === 0 ? (
              <p className="alerta alerta--info">
                Este taller no tiene versiones VALIDADAS. Valídalas en Instrumentos.
              </p>
            ) : null}
          </section>

          {tallerId && versionId ? (
            <div className="rejilla rejilla--dos">
              <section className="tarjeta">
                <h3>Evaluar estudiante</h3>
                {!evaluacion ? (
                  <>
                    <p className="texto-tenue">
                      Aún no hay evaluación para esta versión.
                    </p>
                    <Alerta error={nuevaEvaluacion.error} />
                    {!soloLectura ? (
                      <button
                        type="button"
                        className="boton boton--primario"
                        disabled={nuevaEvaluacion.isPending}
                        onClick={() => nuevaEvaluacion.mutate()}
                      >
                        Crear evaluación
                      </button>
                    ) : null}
                  </>
                ) : soloLectura ? (
                  <p className="alerta alerta--info">
                    Año cerrado: la evaluación es de solo lectura.
                  </p>
                ) : (
                  <form className="formulario" onSubmit={alEvaluar}>
                    <label className="campo">
                      <span>Estudiante</span>
                      <select
                        value={estudianteId}
                        onChange={(evento) => setEstudianteId(evento.target.value)}
                      >
                        {listaEstudiantes.map((estudiante) => (
                          <option key={estudiante.id} value={estudiante.id}>
                            {estudiante.apellidos}, {estudiante.nombres} (
                            {estudiante.run})
                          </option>
                        ))}
                      </select>
                    </label>
                    <Alerta error={versionDetalle.error} />
                    {(versionDetalle.data?.criterios ?? []).map((criterio) => (
                      <div key={criterio.id}>
                        {tipoInstrumento === "RUBRICA" ? (
                          <label className="campo">
                            <span>{criterio.nombre}</span>
                            <select
                              aria-label={`Nivel de ${criterio.nombre}`}
                              value={niveles[criterio.id] ?? ""}
                              onChange={(evento) =>
                                setNiveles({
                                  ...niveles,
                                  [criterio.id]: evento.target.value,
                                })
                              }
                            >
                              {criterio.niveles.map((nivel) => (
                                <option key={nivel.id} value={nivel.id}>
                                  {nivel.nombre} ({nivel.puntaje})
                                </option>
                              ))}
                            </select>
                          </label>
                        ) : (
                          <label className="campo">
                            <span>
                              {criterio.nombre} (0–{criterio.puntaje_maximo})
                            </span>
                            <input
                              type="number"
                              min={0}
                              max={criterio.puntaje_maximo}
                              aria-label={`Puntaje de ${criterio.nombre}`}
                              value={puntajes[criterio.id] ?? 0}
                              onChange={(evento) =>
                                setPuntajes({
                                  ...puntajes,
                                  [criterio.id]: Number(evento.target.value),
                                })
                              }
                            />
                          </label>
                        )}
                      </div>
                    ))}
                    <Alerta error={evaluar.error} />
                    <button
                      type="submit"
                      className="boton boton--primario"
                      disabled={evaluar.isPending || !versionDetalle.data}
                    >
                      Evaluar
                    </button>
                  </form>
                )}
              </section>

              <section className="tarjeta">
                <h3>Resultados y % de logro</h3>
                <Alerta error={detalle.error} />
                {evaluacion ? (
                  <>
                    <p className="texto-tenue">
                      Evaluación del {evaluacion.fecha ?? "año"}.
                    </p>
                    {detalle.data && detalle.data.resultados.length === 0 ? (
                      <p className="texto-tenue">Todavía no hay estudiantes evaluados.</p>
                    ) : null}
                    {detalle.data && detalle.data.resultados.length > 0 ? (
                      <table className="tabla">
                        <thead>
                          <tr>
                            <th>Estudiante</th>
                            <th>Puntaje</th>
                            <th>% de logro</th>
                          </tr>
                        </thead>
                        <tbody>
                          {detalle.data.resultados.map((resultado) => (
                            <tr key={resultado.id}>
                              <td>
                                {resultado.apellidos}, {resultado.nombres}
                              </td>
                              <td>
                                {resultado.puntaje_total}/{resultado.puntaje_maximo}
                              </td>
                              <td>{resultado.porcentaje_logro}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : null}
                  </>
                ) : (
                  <p className="texto-tenue">Crea la evaluación para ver resultados.</p>
                )}
              </section>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
