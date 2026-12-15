import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarCursos, listarEstudiantes } from "../academico/api";
import { HITOS_DIA, type HitoDia } from "../dia/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  listarComparativasCursos,
  listarComparativasNiveles,
  obtenerComparativaEstudiante,
  type AcademicoGrupo,
  type ComparativaEstudiante,
  type CursoComparativa,
  type HabilidadesGrupo,
  type MetricaHito,
  type NivelComparativa,
  type Tendencia,
} from "./api";
import { descargarCsv, type ValorCsv } from "./exportar";
import {
  GraficaBarras,
  GraficaLinea,
  type SerieLinea,
} from "./graficas";

type Vista = "estudiante" | "cursos" | "niveles";
type MetricaGrupo = "dia" | "notas" | "asistencia" | "logro";
type GrupoMetricas = {
  hitos: MetricaHito[];
  academico: AcademicoGrupo;
  habilidades: HabilidadesGrupo;
};

const METRICAS: { valor: MetricaGrupo; etiqueta: string }[] = [
  { valor: "dia", etiqueta: "Promedio DIA global" },
  { valor: "notas", etiqueta: "Promedio de notas" },
  { valor: "asistencia", etiqueta: "Asistencia (%)" },
  { valor: "logro", etiqueta: "Logro en talleres (%)" },
];

const COLOR_GLOBAL = "#1d4ed8";
const COLOR_INDICADOR = "#0f766e";

function etiquetaHito(hito: HitoDia): string {
  return HITOS_DIA.find((item) => item.valor === hito)?.etiqueta ?? hito;
}

function etiquetaTendencia(tendencia: Tendencia): string {
  switch (tendencia) {
    case "MEJORA":
      return "Mejora";
    case "DESCENSO":
      return "Descenso";
    case "ESTABLE":
      return "Estable";
    default:
      return "Sin datos";
  }
}

function formatearNumero(valor: number | null, unidad = ""): string {
  if (valor === null) return "—";
  const numero = Number.isInteger(valor) ? String(valor) : valor.toFixed(2);
  return `${numero}${unidad}`;
}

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

function valorGrupo(
  grupo: GrupoMetricas,
  metrica: MetricaGrupo,
  hito: HitoDia,
): number | null {
  if (metrica === "notas") {
    return grupo.academico.promedio_notas;
  }
  if (metrica === "asistencia") {
    return grupo.academico.promedio_asistencia;
  }
  if (metrica === "logro") {
    return grupo.habilidades.promedio_logro;
  }
  return promedioHito(grupo, hito);
}

function configuracionMetrica(metrica: MetricaGrupo): {
  unidad: string;
  maximo: number;
} {
  if (metrica === "notas") return { unidad: "", maximo: 7 };
  if (metrica === "asistencia" || metrica === "logro") {
    return { unidad: "%", maximo: 100 };
  }
  return { unidad: "", maximo: 100 };
}

function tituloMetrica(metrica: MetricaGrupo, hito: HitoDia): string {
  const base = METRICAS.find((item) => item.valor === metrica)?.etiqueta ?? "";
  return metrica === "dia" ? `${base} · ${etiquetaHito(hito)}` : base;
}

function distribucionHito(grupo: GrupoMetricas, hito: HitoDia): string {
  const metrica = grupo.hitos.find((item) => item.hito === hito);
  if (!metrica) return "—";
  const { bajo, medio, alto } = metrica.distribucion;
  return `B: ${bajo} · M: ${medio} · A: ${alto}`;
}

function promedioHito(grupo: GrupoMetricas, hito: HitoDia): number | null {
  return grupo.hitos.find((item) => item.hito === hito)?.promedio_global ?? null;
}

export function PaginaComparativas() {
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

  const [vista, setVista] = useState<Vista>("estudiante");
  const cursos = useQuery({
    queryKey: ["cursos", establecimientoId, anioId],
    queryFn: () => listarCursos(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [cursoId, setCursoId] = useState("");
  const estudiantes = useQuery({
    queryKey: ["estudiantes", establecimientoId, anioId, cursoId],
    queryFn: () =>
      listarEstudiantes(establecimientoId, anioId, cursoId || undefined),
    enabled: Boolean(seleccionado && anioId && vista === "estudiante"),
  });
  const listaEstudiantes = estudiantes.data ?? [];
  const [estudianteId, setEstudianteId] = useState("");
  useEffect(() => {
    if (vista !== "estudiante") return;
    if (listaEstudiantes.some((item) => item.id === estudianteId)) return;
    setEstudianteId(listaEstudiantes[0]?.id ?? "");
  }, [vista, listaEstudiantes, estudianteId]);

  const [indicador, setIndicador] = useState("");
  const [hitoCursos, setHitoCursos] = useState<HitoDia>("INICIAL");
  const [metricaCursos, setMetricaCursos] = useState<MetricaGrupo>("dia");
  const [hitoNiveles, setHitoNiveles] = useState<HitoDia>("INICIAL");
  const [metricaNiveles, setMetricaNiveles] = useState<MetricaGrupo>("dia");

  const comparativaEstudiante = useQuery({
    queryKey: ["comparativa-estudiante", establecimientoId, anioId, estudianteId],
    queryFn: () =>
      obtenerComparativaEstudiante(establecimientoId, estudianteId, anioId),
    enabled: Boolean(seleccionado && anioId && estudianteId && vista === "estudiante"),
  });

  const comparativaCursos = useQuery({
    queryKey: ["comparativas-cursos", establecimientoId, anioId],
    queryFn: () => listarComparativasCursos(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId && vista === "cursos"),
  });

  const comparativaNiveles = useQuery({
    queryKey: ["comparativas-niveles", establecimientoId, anioId],
    queryFn: () => listarComparativasNiveles(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId && vista === "niveles"),
  });

  const comparativa = comparativaEstudiante.data ?? null;
  const indicadoresDisponibles = Array.from(
    new Set(
      (comparativa?.hitos ?? []).flatMap((hito) =>
        hito.indicadores.map((item) => item.nombre),
      ),
    ),
  ).sort((a, b) => a.localeCompare(b, "es"));

  function construirSeries(datos: ComparativaEstudiante): SerieLinea[] {
    const series: SerieLinea[] = [
      {
        nombre: "Puntaje global",
        color: COLOR_GLOBAL,
        puntos: datos.hitos.map((hito) => ({
          etiqueta: etiquetaHito(hito.hito),
          valor: hito.puntaje_global,
        })),
      },
    ];
    if (indicador) {
      series.push({
        nombre: indicador,
        color: COLOR_INDICADOR,
        puntos: datos.hitos.map((hito) => {
          const encontrado = hito.indicadores.find(
            (item) => item.nombre === indicador,
          );
          return {
            etiqueta: etiquetaHito(hito.hito),
            valor: encontrado?.puntaje ?? null,
          };
        }),
      });
    }
    return series;
  }

  function exportarEstudiante() {
    if (!comparativa) return;
    const filas: ValorCsv[][] = [
      ["Estudiante", `${comparativa.apellidos}, ${comparativa.nombres}`],
      ["RUN", comparativa.run],
      ["Curso", comparativa.curso],
      [],
      ["Hito", "Con resultado", "Puntaje global", "Indicadores"],
      ...comparativa.hitos.map((hito) => [
        etiquetaHito(hito.hito),
        hito.con_resultado,
        hito.puntaje_global,
        hito.indicadores
          .map((item) => `${item.nombre}: ${item.puntaje}`)
          .join(" | "),
      ]),
      [],
      ["Desde", "Hasta", "Variación", "Tendencia"],
      ...comparativa.tramos.map((tramo) => [
        etiquetaHito(tramo.desde),
        etiquetaHito(tramo.hasta),
        tramo.variacion,
        etiquetaTendencia(tramo.tendencia),
      ]),
      [
        "Variación total",
        comparativa.variacion_total,
        "Tendencia",
        etiquetaTendencia(comparativa.tendencia_total),
      ],
      [],
      ["Periodo", "Registros", "Promedio notas", "Promedio asistencia"],
      ...comparativa.academico.periodos.map((periodo) => [
        periodo.periodo,
        periodo.registros,
        periodo.promedio_notas,
        periodo.promedio_asistencia,
      ]),
      [
        "Total",
        comparativa.academico.registros,
        comparativa.academico.promedio_notas,
        comparativa.academico.promedio_asistencia,
      ],
      [],
      ["Evaluaciones", "Promedio % logro"],
      [comparativa.habilidades.evaluaciones, comparativa.habilidades.promedio_logro],
    ];
    descargarCsv(`comparativa-estudiante-${comparativa.run}.csv`, filas);
  }

  function exportarCursos() {
    const filas: ValorCsv[][] = [
      [
        "Curso",
        "Nivel",
        "Estudiantes",
        "DIA Inicial",
        "DIA Intermedio",
        "DIA Final",
        "Notas",
        "Asistencia",
        "% logro",
        "Distribución bajo/medio/alto",
      ],
      ...(comparativaCursos.data ?? []).map((curso) => [
        curso.curso,
        curso.nivel,
        curso.total_estudiantes,
        promedioHito(curso, "INICIAL"),
        promedioHito(curso, "INTERMEDIO"),
        promedioHito(curso, "FINAL"),
        curso.academico.promedio_notas,
        curso.academico.promedio_asistencia,
        curso.habilidades.promedio_logro,
        distribucionHito(curso, hitoCursos),
      ]),
    ];
    descargarCsv("comparativa-cursos.csv", filas);
  }

  function exportarNiveles() {
    const filas: ValorCsv[][] = [
      [
        "Nivel",
        "Cursos",
        "Estudiantes",
        "DIA Inicial",
        "DIA Intermedio",
        "DIA Final",
        "Notas",
        "Asistencia",
        "% logro",
        "Distribución bajo/medio/alto",
      ],
      ...(comparativaNiveles.data ?? []).map((nivel) => [
        nivel.nivel,
        nivel.cursos.join(" | "),
        nivel.total_estudiantes,
        promedioHito(nivel, "INICIAL"),
        promedioHito(nivel, "INTERMEDIO"),
        promedioHito(nivel, "FINAL"),
        nivel.academico.promedio_notas,
        nivel.academico.promedio_asistencia,
        nivel.habilidades.promedio_logro,
        distribucionHito(nivel, hitoNiveles),
      ]),
    ];
    descargarCsv("comparativa-niveles.csv", filas);
  }

  const datosCursos: CursoComparativa[] = comparativaCursos.data ?? [];
  const datosNiveles: NivelComparativa[] = comparativaNiveles.data ?? [];
  const configCursos = configuracionMetrica(metricaCursos);
  const configNiveles = configuracionMetrica(metricaNiveles);

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Comparativas</h2>
          <p>
            Motor de gráficas comparativas: estudiante vs. sí mismo, curso vs.
            curso y nivel vs. nivel, con filtros y exportación CSV.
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
                  onChange={(evento) => setAnioId(evento.target.value)}
                >
                  {(anios.data ?? []).map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.nombre}
                    </option>
                  ))}
                </select>
              </label>
              <div className="pestanas" role="tablist" aria-label="Comparativa">
                {(
                  [
                    ["estudiante", "Estudiante vs. sí mismo"],
                    ["cursos", "Curso vs. curso"],
                    ["niveles", "Nivel vs. nivel"],
                  ] as [Vista, string][]
                ).map(([clave, etiqueta]) => (
                  <button
                    key={clave}
                    type="button"
                    role="tab"
                    aria-selected={vista === clave}
                    className={
                      vista === clave
                        ? "pestana pestana--activa"
                        : "pestana"
                    }
                    onClick={() => setVista(clave)}
                  >
                    {etiqueta}
                  </button>
                ))}
              </div>
            </div>
          </section>

          {vista === "estudiante" ? (
            <>
              <section className="tarjeta">
                <div className="rejilla rejilla--dos">
                  <label className="campo">
                    <span>Curso</span>
                    <select
                      value={cursoId}
                      onChange={(evento) => {
                        setCursoId(evento.target.value);
                        setEstudianteId("");
                        setIndicador("");
                      }}
                    >
                      <option value="">Todos los cursos</option>
                      {(cursos.data ?? []).map((curso) => (
                        <option key={curso.id} value={curso.id}>
                          {curso.nombre}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="campo">
                    <span>Estudiante</span>
                    <select
                      value={estudianteId}
                      onChange={(evento) => {
                        setEstudianteId(evento.target.value);
                        setIndicador("");
                      }}
                    >
                      {listaEstudiantes.map((estudiante) => (
                        <option key={estudiante.id} value={estudiante.id}>
                          {estudiante.apellidos}, {estudiante.nombres} ({estudiante.run})
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="campo">
                    <span>Indicador DIA</span>
                    <select
                      value={indicador}
                      onChange={(evento) => setIndicador(evento.target.value)}
                    >
                      <option value="">Solo puntaje global</option>
                      {indicadoresDisponibles.map((nombre) => (
                        <option key={nombre} value={nombre}>
                          {nombre}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <Alerta error={comparativaEstudiante.error} />
              </section>

              {!estudianteId ? (
                <p className="texto-tenue">
                  Selecciona un estudiante para ver su evolución.
                </p>
              ) : comparativa ? (
                <section className="tarjeta">
                  <div className="cabecera-grafica">
                    <div>
                      <h3>
                        {comparativa.apellidos}, {comparativa.nombres}
                      </h3>
                      <p className="texto-tenue">
                        {comparativa.run} · {comparativa.curso}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="boton boton--secundario"
                      onClick={exportarEstudiante}
                    >
                      Exportar estudiante CSV
                    </button>
                  </div>
                  <p className="metrica-tendencia">
                    <span>
                      Variación inicial → final:{" "}
                      <strong>
                        {formatearNumero(comparativa.variacion_total)}
                      </strong>
                    </span>
                    <span
                      className={`insignia insignia--tendencia-${comparativa.tendencia_total.toLowerCase()}`}
                    >
                      {etiquetaTendencia(comparativa.tendencia_total)}
                    </span>
                  </p>
                  <GraficaLinea
                    titulo={`Evolución DIA de ${comparativa.nombres} ${comparativa.apellidos}`}
                    series={construirSeries(comparativa)}
                  />
                  <table className="tabla">
                    <thead>
                      <tr>
                        <th>Desde</th>
                        <th>Hasta</th>
                        <th>Variación</th>
                        <th>Tendencia</th>
                      </tr>
                    </thead>
                    <tbody>
                      {comparativa.tramos.map((tramo) => (
                        <tr key={`${tramo.desde}-${tramo.hasta}`}>
                          <td>{etiquetaHito(tramo.desde)}</td>
                          <td>{etiquetaHito(tramo.hasta)}</td>
                          <td>{formatearNumero(tramo.variacion)}</td>
                          <td>{etiquetaTendencia(tramo.tendencia)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="rejilla rejilla--dos">
                    <div>
                      <h4>Académico (Appoderado)</h4>
                      <p className="texto-tenue">
                        Promedio de notas:{" "}
                        <strong>
                          {formatearNumero(comparativa.academico.promedio_notas)}
                        </strong>{" "}
                        · Asistencia:{" "}
                        <strong>
                          {formatearNumero(
                            comparativa.academico.promedio_asistencia,
                            "%",
                          )}
                        </strong>{" "}
                        · Registros: {comparativa.academico.registros}
                      </p>
                      {comparativa.academico.periodos.length > 0 ? (
                        <GraficaBarras
                          titulo="Promedio de notas por período"
                          maximo={7}
                          datos={comparativa.academico.periodos.map((periodo) => ({
                            etiqueta: periodo.periodo,
                            valor: periodo.promedio_notas,
                          }))}
                        />
                      ) : (
                        <p className="texto-tenue">
                          Sin registros de Appoderado para este estudiante.
                        </p>
                      )}
                    </div>
                    <div>
                      <h4>Habilidades (talleres)</h4>
                      <p className="texto-tenue">
                        Promedio de logro:{" "}
                        <strong>
                          {formatearNumero(
                            comparativa.habilidades.promedio_logro,
                            "%",
                          )}
                        </strong>{" "}
                        · Evaluaciones: {comparativa.habilidades.evaluaciones}
                      </p>
                      {comparativa.academico.periodos.length > 0 ? (
                        <table className="tabla">
                          <thead>
                            <tr>
                              <th>Período</th>
                              <th>Registros</th>
                              <th>Notas</th>
                              <th>Asistencia</th>
                            </tr>
                          </thead>
                          <tbody>
                            {comparativa.academico.periodos.map((periodo) => (
                              <tr key={periodo.periodo}>
                                <td>{periodo.periodo}</td>
                                <td>{periodo.registros}</td>
                                <td>{formatearNumero(periodo.promedio_notas)}</td>
                                <td>
                                  {formatearNumero(
                                    periodo.promedio_asistencia,
                                    "%",
                                  )}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      ) : null}
                    </div>
                  </div>
                </section>
              ) : comparativaEstudiante.isLoading ? (
                <p className="texto-tenue">Cargando comparativa…</p>
              ) : null}
            </>
          ) : null}

          {vista === "cursos" ? (
            <>
              <section className="tarjeta">
                <div className="rejilla rejilla--dos">
                  <label className="campo">
                    <span>Métrica</span>
                    <select
                      value={metricaCursos}
                      onChange={(evento) =>
                        setMetricaCursos(evento.target.value as MetricaGrupo)
                      }
                    >
                      {METRICAS.map((item) => (
                        <option key={item.valor} value={item.valor}>
                          {item.etiqueta}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="campo">
                    <span>Hito DIA</span>
                    <select
                      value={hitoCursos}
                      onChange={(evento) =>
                        setHitoCursos(evento.target.value as HitoDia)
                      }
                    >
                      {HITOS_DIA.map((item) => (
                        <option key={item.valor} value={item.valor}>
                          {item.etiqueta}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <div className="cabecera-grafica">
                  <p className="texto-tenue">
                    {datosCursos.length} curso(s) en el año seleccionado.
                  </p>
                  <button
                    type="button"
                    className="boton boton--secundario"
                    onClick={exportarCursos}
                  >
                    Exportar cursos CSV
                  </button>
                </div>
                <Alerta error={comparativaCursos.error} />
                {comparativaCursos.isLoading ? (
                  <p className="texto-tenue">Cargando cursos…</p>
                ) : (
                  <>
                    <GraficaBarras
                      titulo={`Curso vs. curso · ${tituloMetrica(
                        metricaCursos,
                        hitoCursos,
                      )}`}
                      datos={datosCursos.map((curso) => ({
                        etiqueta: curso.curso,
                        valor: valorGrupo(curso, metricaCursos, hitoCursos),
                      }))}
                      unidad={configCursos.unidad}
                      maximo={configCursos.maximo}
                    />
                    <table className="tabla">
                      <thead>
                        <tr>
                          <th>Curso</th>
                          <th>Nivel</th>
                          <th>Estudiantes</th>
                          <th>DIA Inicial</th>
                          <th>DIA Intermedio</th>
                          <th>DIA Final</th>
                          <th>Notas</th>
                          <th>Asistencia</th>
                          <th>% logro</th>
                          <th>Distribución</th>
                        </tr>
                      </thead>
                      <tbody>
                        {datosCursos.map((curso) => (
                          <tr key={curso.curso_id}>
                            <td>{curso.curso}</td>
                            <td>{curso.nivel || "—"}</td>
                            <td>{curso.total_estudiantes}</td>
                            <td>{formatearNumero(promedioHito(curso, "INICIAL"))}</td>
                            <td>{formatearNumero(promedioHito(curso, "INTERMEDIO"))}</td>
                            <td>{formatearNumero(promedioHito(curso, "FINAL"))}</td>
                            <td>{formatearNumero(curso.academico.promedio_notas)}</td>
                            <td>
                              {formatearNumero(
                                curso.academico.promedio_asistencia,
                                "%",
                              )}
                            </td>
                            <td>
                              {formatearNumero(
                                curso.habilidades.promedio_logro,
                                "%",
                              )}
                            </td>
                            <td>{distribucionHito(curso, hitoCursos)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </>
                )}
              </section>
            </>
          ) : null}

          {vista === "niveles" ? (
            <>
              <section className="tarjeta">
                <div className="rejilla rejilla--dos">
                  <label className="campo">
                    <span>Métrica</span>
                    <select
                      value={metricaNiveles}
                      onChange={(evento) =>
                        setMetricaNiveles(evento.target.value as MetricaGrupo)
                      }
                    >
                      {METRICAS.map((item) => (
                        <option key={item.valor} value={item.valor}>
                          {item.etiqueta}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="campo">
                    <span>Hito DIA</span>
                    <select
                      value={hitoNiveles}
                      onChange={(evento) =>
                        setHitoNiveles(evento.target.value as HitoDia)
                      }
                    >
                      {HITOS_DIA.map((item) => (
                        <option key={item.valor} value={item.valor}>
                          {item.etiqueta}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <div className="cabecera-grafica">
                  <p className="texto-tenue">
                    {datosNiveles.length} nivel(es) en el año seleccionado.
                  </p>
                  <button
                    type="button"
                    className="boton boton--secundario"
                    onClick={exportarNiveles}
                  >
                    Exportar niveles CSV
                  </button>
                </div>
                <Alerta error={comparativaNiveles.error} />
                {comparativaNiveles.isLoading ? (
                  <p className="texto-tenue">Cargando niveles…</p>
                ) : (
                  <>
                    <GraficaBarras
                      titulo={`Nivel vs. nivel · ${tituloMetrica(
                        metricaNiveles,
                        hitoNiveles,
                      )}`}
                      datos={datosNiveles.map((nivel) => ({
                        etiqueta: nivel.nivel,
                        valor: valorGrupo(nivel, metricaNiveles, hitoNiveles),
                      }))}
                      unidad={configNiveles.unidad}
                      maximo={configNiveles.maximo}
                    />
                    <table className="tabla">
                      <thead>
                        <tr>
                          <th>Nivel</th>
                          <th>Cursos</th>
                          <th>Estudiantes</th>
                          <th>DIA Inicial</th>
                          <th>DIA Intermedio</th>
                          <th>DIA Final</th>
                          <th>Notas</th>
                          <th>Asistencia</th>
                          <th>% logro</th>
                          <th>Distribución</th>
                        </tr>
                      </thead>
                      <tbody>
                        {datosNiveles.map((nivel) => (
                          <tr key={nivel.nivel}>
                            <td>{nivel.nivel}</td>
                            <td>{nivel.cursos.join(", ")}</td>
                            <td>{nivel.total_estudiantes}</td>
                            <td>{formatearNumero(promedioHito(nivel, "INICIAL"))}</td>
                            <td>{formatearNumero(promedioHito(nivel, "INTERMEDIO"))}</td>
                            <td>{formatearNumero(promedioHito(nivel, "FINAL"))}</td>
                            <td>{formatearNumero(nivel.academico.promedio_notas)}</td>
                            <td>
                              {formatearNumero(
                                nivel.academico.promedio_asistencia,
                                "%",
                              )}
                            </td>
                            <td>
                              {formatearNumero(
                                nivel.habilidades.promedio_logro,
                                "%",
                              )}
                            </td>
                            <td>{distribucionHito(nivel, hitoNiveles)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </>
                )}
              </section>
            </>
          ) : null}
        </>
      )}
    </div>
  );
}
